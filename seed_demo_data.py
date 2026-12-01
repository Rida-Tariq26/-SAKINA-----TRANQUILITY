"""
seed_demo_data.py — Idempotent synthetic demo data seeder for Sakina (local dev only).

Seeds realistic mood logs and journal reflections from 2026-11-01 through 2026-12-05
(inclusive) under the authenticated user matching TARGET_EMAIL (veiledstar01@gmail.com).

Writes to:
  - Supabase PostgreSQL (when configured in .env)
  - Local SQLite (sakina.db)
  - Legacy MCP JSON (mood_log.json)

Usage:
  python seed_demo_data.py           # Seed (idempotent; skips already-present timestamps)
  python seed_demo_data.py --verify  # Inspect counts, date coverage, and sample rows
  python seed_demo_data.py --cleanup # Remove only the seeded demo entries
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

load_dotenv()

import database
from mood_tracker import MOOD_LOG_FILE, TRACKABLE_EMOTIONS

TARGET_EMAIL = "veiledstar01@gmail.com"
START_DATE = date(2026, 11, 1)
END_DATE = date(2026, 12, 5)
RNG_SEED = 20261101

JOURNAL_MOOD_OPTIONS = {
    "Calm",
    "Grateful",
    "Reflective",
    "Peaceful",
    "Hopeful",
    "Content",
    "Overwhelmed",
    "Anxious",
    "Heavy",
}


# ─────────────────────────────────────────────────────────────────────────────
# REALISTIC SYNTHETIC MOOD DATA GENERATOR (Nov 1 – Dec 5, 2026)
# ─────────────────────────────────────────────────────────────────────────────

MOOD_NOTES_BY_STATE: Dict[str, List[str]] = {
    "anxiety": [
        "Too many tabs open in my head before tomorrow's deadline.",
        "Tight chest after checking my inbox, trying to breathe through it.",
        "Worried about falling behind on readings this week.",
        "Felt a wave of nerves before the afternoon meeting.",
        "Mind racing a bit tonight, hard to switch off.",
        "Low-level worry humming in the background today.",
    ],
    "overwhelmed": [
        "Everything piled up at once—work tasks, errands, and family calls.",
        "Staring at my to-do list and not sure where to start.",
        "Back-to-back responsibilities left zero breathing room today.",
        "Brain feels completely saturated after hours of screen time.",
        "Carrying too much at once; need to drop something off the list.",
    ],
    "restlessness": [
        "Could not settle into deep focus all morning.",
        "Fidgety energy after skipping my afternoon walk.",
        "Tossing thoughts around even though I am tired.",
        "Keep jumping between tasks without finishing one.",
        "Unsettled feeling before Maghrib, went for fresh air.",
    ],
    "loneliness": [
        "Quiet apartment felt a little too quiet this evening.",
        "Missed having family around the dinner table tonight.",
        "Everyone seemed busy today; felt a bit disconnected.",
    ],
    "guilt": [
        "Beat myself up for procrastinating on the report again.",
        "Felt bad for snapping briefly during a tired conversation.",
        "Wish I had protected time for prayer instead of scrolling.",
    ],
    "grief": [
        "An old memory surfaced out of nowhere this afternoon.",
        "Missing someone I cannot call anymore; sat with it quietly.",
    ],
    "calm": [
        "Quiet morning tea before anyone else was awake.",
        "Fajr prayer and ten minutes of stillness set a gentle tone.",
        "Finished my main task early and took an unhurried walk.",
        "Mind feels clear and unhurried for the first time in days.",
        "Soft evening rain helped everything slow down.",
    ],
    "gratitude": [
        "Grateful for a long, reassuring phone call with Ammi.",
        "Small kindness from a colleague made the whole afternoon lighter.",
        "Thankful for health, warm food, and a roof over my head.",
        "Alhamdulillah for getting through a tough week intact.",
        "Appreciated how steady today felt compared to last month.",
    ],
    "contentment": [
        "Nothing dramatic happened today, and that felt like a blessing.",
        "Cooked a simple meal, read a few pages, and felt enough.",
        "At ease with moving at a slower, sustainable pace.",
        "Clean desk, finished work on time, peaceful evening.",
    ],
    "hope": [
        "Finally see a clear path through the rest of the semester.",
        "Woke up feeling like the heavy fog is starting to lift.",
        "Made a realistic plan for next week and actually feel good about it.",
        "Du'a felt especially sincere tonight; trusting what comes next.",
    ],
}

# Day-by-day arc templates (35 days: 2026-11-01 to 2026-12-05)
# Higher intensity in Phase 2 represents heavier emotional load; Phase 3-4 eases down
# so analyze_trends() reflects a human stressful stretch -> gradual recovery arc.
DAILY_MOOD_PLAN: List[Dict[str, Any]] = [
    # Phase 1: Nov 1 - Nov 7 (Mild-moderate baseline, settling into November)
    {"date": "2026-11-01", "entries": [("calm", 4), ("restlessness", 5)]},
    {"date": "2026-11-02", "entries": [("anxiety", 6), ("restlessness", 5), ("calm", 4)]},
    {"date": "2026-11-03", "entries": [("calm", 2)]},  # quiet low-intensity day
    {"date": "2026-11-04", "entries": [("anxiety", 6), ("gratitude", 4)]},
    {"date": "2026-11-05", "entries": [("restlessness", 6), ("overwhelmed", 7)]},
    {"date": "2026-11-06", "entries": [("contentment", 3), ("hope", 4)]},
    {"date": "2026-11-07", "entries": [("calm", 3), ("gratitude", 3)]},
    # Phase 2: Nov 8 - Nov 16 (Stressful stretch & a couple of heavy days)
    {"date": "2026-11-08", "entries": [("restlessness", 6), ("anxiety", 7)]},
    {"date": "2026-11-09", "entries": [("overwhelmed", 7), ("anxiety", 7), ("guilt", 6)]},
    {"date": "2026-11-10", "entries": [("anxiety", 8), ("restlessness", 7)]},
    {"date": "2026-11-11", "entries": [("overwhelmed", 9), ("anxiety", 8), ("loneliness", 7)]},  # heavy day
    {"date": "2026-11-12", "entries": [("anxiety", 7), ("calm", 5)]},
    {"date": "2026-11-13", "entries": [("restlessness", 7), ("guilt", 6)]},
    {"date": "2026-11-14", "entries": [("overwhelmed", 8), ("grief", 8), ("loneliness", 8)]},  # heavy day
    {"date": "2026-11-15", "entries": [("anxiety", 7), ("hope", 5)]},
    {"date": "2026-11-16", "entries": [("overwhelmed", 7), ("restlessness", 6), ("calm", 4)]},
    # Phase 3: Nov 17 - Nov 25 (Turning the corner, mixed recovery & noise)
    {"date": "2026-11-17", "entries": [("hope", 5), ("anxiety", 5)]},
    {"date": "2026-11-18", "entries": [("calm", 4), ("gratitude", 4)]},
    {"date": "2026-11-19", "entries": [("restlessness", 6), ("anxiety", 6)]},  # mid-recovery dip
    {"date": "2026-11-20", "entries": [("calm", 2)]},  # low-intensity quiet day
    {"date": "2026-11-21", "entries": [("contentment", 4), ("gratitude", 3)]},
    {"date": "2026-11-22", "entries": [("loneliness", 5), ("calm", 3)]},
    {"date": "2026-11-23", "entries": [("anxiety", 5), ("hope", 4), ("calm", 3)]},
    {"date": "2026-11-24", "entries": [("contentment", 3), ("gratitude", 3)]},
    {"date": "2026-11-25", "entries": [("restlessness", 5), ("hope", 4)]},
    # Phase 4: Nov 26 - Dec 5 (Steadier grounding & slow improvement)
    {"date": "2026-11-26", "entries": [("gratitude", 3), ("calm", 3)]},
    {"date": "2026-11-27", "entries": [("calm", 2), ("contentment", 3)]},
    {"date": "2026-11-28", "entries": [("anxiety", 4), ("calm", 3)]},  # mild noise
    {"date": "2026-11-29", "entries": [("hope", 3), ("gratitude", 2)]},
    {"date": "2026-11-30", "entries": [("calm", 3), ("contentment", 3), ("gratitude", 2)]},
    {"date": "2026-12-01", "entries": [("calm", 2), ("hope", 3)]},
    {"date": "2026-12-02", "entries": [("restlessness", 4), ("calm", 3)]},
    {"date": "2026-12-03", "entries": [("gratitude", 2), ("contentment", 2)]},
    {"date": "2026-12-04", "entries": [("calm", 3), ("hope", 3)]},
    {"date": "2026-12-05", "entries": [("gratitude", 2), ("contentment", 2), ("calm", 2)]},
]


def build_mood_entries() -> List[Dict[str, Any]]:
    """Build deterministic, realistic mood entries for Nov 1 – Dec 5, 2026."""
    rng = random.Random(RNG_SEED)
    note_cursors: Dict[str, int] = {k: 0 for k in MOOD_NOTES_BY_STATE}
    entries: List[Dict[str, Any]] = []

    # Time slots in UTC (04:00–18:59 UTC = 09:00–23:59 PKT) so calendar date matches UTC & local.
    slot_windows = [
        (4, 7),    # morning
        (9, 13),   # afternoon
        (14, 18),  # evening
    ]

    for day_plan in DAILY_MOOD_PLAN:
        day_str = day_plan["date"]
        day_dt = datetime.strptime(day_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        day_items = day_plan["entries"]

        if len(day_items) == 1:
            chosen_slots = [rng.choice(slot_windows)]
        elif len(day_items) == 2:
            chosen_slots = [slot_windows[0], slot_windows[2]] if rng.random() < 0.6 else [slot_windows[0], slot_windows[1]]
        else:
            chosen_slots = slot_windows

        for (state, intensity), (h_start, h_end) in zip(day_items, chosen_slots):
            assert state in TRACKABLE_EMOTIONS, f"Unsupported emotion: {state}"
            assert 1 <= intensity <= 10, f"Invalid intensity: {intensity}"

            hour = rng.randint(h_start, h_end)
            minute = rng.randint(0, 59)
            second = rng.randint(0, 59)
            ts = day_dt.replace(hour=hour, minute=minute, second=second).isoformat()

            # ~60% of entries get a short natural note
            note = ""
            if rng.random() < 0.62:
                pool = MOOD_NOTES_BY_STATE.get(state, [])
                if pool:
                    idx = note_cursors[state] % len(pool)
                    note = pool[idx]
                    note_cursors[state] += 1

            entries.append({
                "timestamp": ts,
                "state": state,
                "intensity": intensity,
                "note": note,
            })

    entries.sort(key=lambda item: item["timestamp"])
    return entries


# ─────────────────────────────────────────────────────────────────────────────
# REALISTIC SYNTHETIC JOURNAL DATA (Nov 1 – Dec 5, 2026; 5 skipped days = 30 entries)
# ─────────────────────────────────────────────────────────────────────────────

JOURNAL_DATA: List[Dict[str, str]] = [
    {
        "date": "2026-11-01",
        "title": "A Quiet Start to November",
        "mood": "Calm",
        "prompt": "What is one meaningful intention (niyyah) that you want to bring into tomorrow?",
        "content": (
            "November arrived quietly this morning. I woke up a little earlier than usual, made warm chai, "
            "and sat by the window for ten minutes before touching my phone. The past few weeks felt scattered, "
            "so my main intention for this month is simple: move at a steadier pace and stop treating every minor "
            "task like an emergency. I have plenty of work ahead, between study deadlines and keeping up with daily "
            "routines, but starting the month with Fajr on time and an unhurried breath reminded me that barakah "
            "lives in consistency, not frantic rushing. Bismillah for a calmer chapter."
        ),
    },
    {
        "date": "2026-11-02",
        "title": "Inbox Noise and Shallow Breaths",
        "mood": "Anxious",
        "prompt": "",
        "content": (
            "By noon my inbox had already stacked up with three new deliverables and a schedule change I had not "
            "budgeted time for. I noticed my shoulders creeping up toward my ears while staring at the screen. "
            "Whenever deadlines shift, my brain immediately jumps to worst-case scenarios instead of looking at "
            "the next single hour. After Asr I forced myself to close the laptop for fifteen minutes and drink water "
            "away from my desk. Nothing magically disappeared, yet the panic softened into something manageable. "
            "I wrote down just three priorities for tomorrow so I do not wake up feeling chased."
        ),
    },
    {
        "date": "2026-11-03",
        "title": "Nothing Big, Everything Enough",
        "mood": "Content",
        "prompt": "What is a small, quiet blessing that happened today that you might usually overlook?",
        "content": (
            "Today was remarkably ordinary, and I am realizing how underrated ordinary days are. No sudden fires "
            "to put out, no heavy news, just steady progress on reading notes and a clean kitchen before Maghrib. "
            "My younger cousin sent a silly voice note that made me laugh out loud in the middle of the afternoon. "
            "Sometimes I forget that peace does not require everything in life to be figured out; it can just mean "
            "noticing the warmth of sunlight on the floor and saying Alhamdulillah for an unremarkable Tuesday."
        ),
    },
    {
        "date": "2026-11-04",
        "title": "Balancing Focus and Worry",
        "mood": "Reflective",
        "prompt": "",
        "content": (
            "I got through most of my study block today, though my attention kept drifting toward how much is still "
            "left before mid-month. Ammi called in the evening to check if I had eaten proper food instead of living "
            "on toast and tea. Hearing her voice grounded me more than I expected. It is funny how family reminders "
            "about small things—eating dinner, sleeping on time—bring you back into your body when your mind has been "
            "floating in spreadsheets and lecture slides all day. Need to protect my sleep tonight."
        ),
    },
    {
        "date": "2026-11-05",
        "title": "Too Many Open Loops",
        "mood": "Overwhelmed",
        "prompt": "Write down everything currently overwhelming your mind, and gently cross out what you cannot solve today.",
        "content": (
            "Everything felt loud today. Two assignments collided with errands I kept putting off, and by four "
            "o'clock my brain felt like a browser with thirty frozen tabs. I tried pushing harder for an hour, which "
            "only made me reread the same paragraph five times. Eventually I grabbed scrap paper, dumped every task "
            "out of my head, and drew a line under the two items that actually matter before Friday. The rest can wait. "
            "Doing everything imperfectly at once is exhausting; doing one honest thing at a time feels humane."
        ),
    },
    {
        "date": "2026-11-06",
        "title": "Jumu'ah Reset",
        "mood": "Peaceful",
        "prompt": "",
        "content": (
            "Friday always feels like a built-in exhale in the week. Stepping away from work for Jumu'ah and reading "
            "Surah Al-Kahf slowed my pulse down in a way no productivity trick ever has. The khutbah touched on "
            "trusting Allah's timing while still putting in sincere effort, which hit right where I needed it. "
            "Afterward I grabbed lunch with a friend and we talked about life without bringing up work once. "
            "Coming home before sunset with a lighter chest reminded me why guarding this weekly rhythm matters."
        ),
    },
    # Nov 7 skipped for realism
    {
        "date": "2026-11-08",
        "title": "Sunday Dread Creeping In",
        "mood": "Anxious",
        "prompt": "Is the thought that has been repeating in your head true, or is it merely anxiety in disguise?",
        "content": (
            "Sunday evening brought that familiar tightness in my stomach as I looked at the week ahead. Five solid "
            "days of meetings, project prep, and catch-up reading are waiting tomorrow morning. When I look closely at "
            "the thought repeating in my head—that I am already behind—it is mostly anxiety exaggerating the hill "
            "before I have even taken a step. I packed my bag, laid out clothes for tomorrow, and made a short du'a "
            "for clarity and energy. Tomorrow only asks for tomorrow's effort, not the whole month's."
        ),
    },
    {
        "date": "2026-11-09",
        "title": "Running on Fumes",
        "mood": "Overwhelmed",
        "prompt": "",
        "content": (
            "Today tested my patience from the first hour. A group task needed last-minute fixes, my notes were "
            "disorganized, and I skipped lunch without realizing until my hands felt shaky at three. I hate how "
            "quickly self-care is the first thing I sacrifice when life speeds up. By Isha I was too drained to be "
            "hard on myself, which might actually be a good thing. I prayed slowly, apologized to Allah for my "
            "impatience today, and promised myself a real meal and an early bed instead of doomscrolling."
        ),
    },
    {
        "date": "2026-11-10",
        "title": "Trying to Keep Up",
        "mood": "Anxious",
        "prompt": "",
        "content": (
            "My mind felt noisy all afternoon. Even during quiet moments, I kept rehearsing conversations and "
            "mentally checking off lists. It is tiring to feel constantly slightly behind, even when people around "
            "me think I am handling things fine. One small mercy today was a fifteen-minute walk after Maghrib—the "
            "cool November air broke the loop in my head just enough to let me breathe. I am learning that rest "
            "cannot be earned only after every task is finished, because tasks never truly finish."
        ),
    },
    {
        "date": "2026-11-11",
        "title": "A Heavy Wednesday",
        "mood": "Heavy",
        "prompt": "If you were to set down all heavy burdens for just the next ten minutes, what would that feel like?",
        "content": (
            "Today was genuinely heavy. Feedback on a draft came back sharper than I expected, and combined with "
            "poor sleep and missing home, it hit harder than it normally would. I sat on the edge of my bed after "
            "work feeling stretched thin and honestly a bit discouraged. In sujood during Isha, I did not even have "
            "eloquent words—just asked Allah to carry what felt too dense for me tonight. Sometimes growth looks less "
            "like conquering a mountain and more like admitting you are tired and letting yourself cry quietly."
        ),
    },
    {
        "date": "2026-11-12",
        "title": "Picking Up the Pieces Gently",
        "mood": "Reflective",
        "prompt": "",
        "content": (
            "Woke up still tired from yesterday, though the sharpest edge had dulled. Instead of spiraling over the "
            "critique I received, I read the comments again with fresh eyes and realized half of them are actually "
            "helpful once my ego steps out of the way. That took some swallowing, but it feels lighter to treat "
            "feedback as direction rather than judgment. I worked steadily for three hours, took breaks on purpose, "
            "and stopped at six. Progress felt slower today, yet much healthier."
        ),
    },
    # Nov 13 skipped for realism
    {
        "date": "2026-11-14",
        "title": "Missing Home Tonight",
        "mood": "Heavy",
        "prompt": "",
        "content": (
            "Saturdays can feel unexpectedly lonely when everyone around you seems to have weekend plans and you are "
            "too exhausted to socialize. I missed the noise of my family's kitchen—the clatter of cups, someone asking "
            "for tea, half-finished conversations from across the room. An old wave of sadness sat quietly beside me "
            "all afternoon. I ended up calling Baba for twenty minutes, and even though we mostly talked about "
            "weather and groceries, hearing his steady voice eased the ache. Going to make warm soup and turn in early."
        ),
    },
    {
        "date": "2026-11-15",
        "title": "A Small Glimmer",
        "mood": "Hopeful",
        "prompt": "In what area of your life are you being asked to practice more sabr (patience)?",
        "content": (
            "After a bruising week, today finally felt like turning a corner. I finished revising the difficult "
            "section I had been dreading, and it actually came together cleanly. More than the work itself, I noticed "
            "my inner tone was gentler—less panic, more sabr with the process. Sabr is not passive waiting; lately "
            "it feels like showing up cleanly even when you cannot see the whole staircase yet. I am still tired, "
            "but for the first time in days I feel hopeful about the second half of November."
        ),
    },
    {
        "date": "2026-11-16",
        "title": "Clearing the Clutter",
        "mood": "Reflective",
        "prompt": "",
        "content": (
            "Spent the morning untangling loose ends from last week and tidying my room. It is wild how much mental "
            "static clears up just by folding laundry and wiping down the desk. Midday still got busy with emails "
            "and study prep, yet I handled it without losing my footing. In the evening I listened to a short reminder "
            "on gratitude in hardship while washing dishes. Slowly realizing that half of my stress comes from fighting "
            "the pace of reality instead of working faithfully inside it."
        ),
    },
    {
        "date": "2026-11-17",
        "title": "Steadier Ground",
        "mood": "Hopeful",
        "prompt": "",
        "content": (
            "Woke up before dawn with a surprisingly clear head. Prayed Tahajjud briefly—just two rak'ahs and a "
            "quiet conversation—and felt a deep reassurance settle in. Work still had its moments of friction, "
            "and a small wave of worry popped up around noon, but it passed quickly like weather instead of setting "
            "up camp. I am starting to recognize my early stress signals before they snowball, which feels like real "
            "personal growth compared to how October went."
        ),
    },
    {
        "date": "2026-11-18",
        "title": "Thankful for Quiet Helpers",
        "mood": "Grateful",
        "prompt": "Who is someone whose presence brings calm to your life, and why are you grateful for them?",
        "content": (
            "A friend checked in out of the blue today just to ask how my week was going—no favor needed, no agenda. "
            "We talked for fifteen minutes over coffee between classes and it lifted my spirits for hours. It reminded "
            "me how much quiet companionship softens hard seasons, and made me want to be that person for someone else "
            "this week. I also finally submitted the revised draft I stressed over last Wednesday. Feeling deeply "
            "grateful for small mercies and people who notice."
        ),
    },
    {
        "date": "2026-11-19",
        "title": "Old Habits Knocking",
        "mood": "Anxious",
        "prompt": "",
        "content": (
            "Had a brief dip today—nothing catastrophic, just old perfectionist habits sneaking back in while preparing "
            "my notes. I caught myself spending forty minutes tweaking formatting instead of resting when I was clearly "
            "done. Restlessness always disguises itself as productivity when I am slightly anxious. Instead of getting "
            "frustrated about slipping back into overdrive, I shut the notebook, made peppermint tea, and read a few "
            "pages of a book purely for pleasure. Learning to interrupt the spiral faster counts as a win."
        ),
    },
    # Nov 20 skipped for realism
    {
        "date": "2026-11-21",
        "title": "Slow Saturday Morning",
        "mood": "Peaceful",
        "prompt": "What was the most peaceful moment of your day today?",
        "content": (
            "Sat on the balcony with breakfast and zero notifications until ten o'clock. The morning breeze was crisp "
            "and the street below was still half-asleep. Doing nothing for an hour without feeling guilty felt foreign "
            "at first, then deeply restorative. Later I helped my sister brainstorm her university application over "
            "video call and loved seeing her excited about what comes next. Days like this refill the tank quietly."
        ),
    },
    {
        "date": "2026-11-22",
        "title": "Sitting With Quiet",
        "mood": "Calm",
        "prompt": "",
        "content": (
            "A bit of loneliness showed up around afternoon tea time, softer than last week, more like a passing "
            "shadow than a storm. Instead of trying to distract myself with endless videos, I went for a walk in the "
            "park and watched families and kids playing before sunset. Being around gentle everyday life helped me "
            "feel connected without needing to force conversation. Came back, prayed Maghrib, and felt settled."
        ),
    },
    {
        "date": "2026-11-23",
        "title": "One Brick at a Time",
        "mood": "Hopeful",
        "prompt": "",
        "content": (
            "Monday started busy, yet I noticed how differently I carried it compared to two weeks ago. When two "
            "requests overlapped, I simply communicated an honest timeline instead of quietly panicking and overpromising. "
            "Saying 'I can get this to you by Wednesday morning' felt surprisingly freeing. Setting realistic boundaries "
            "is a form of honesty—with others and with myself. Ending the night thankful for steady progress."
        ),
    },
    {
        "date": "2026-11-24",
        "title": "Warmth in Small Routines",
        "mood": "Content",
        "prompt": "Write about three simple comforts in your physical space that you are thankful for.",
        "content": (
            "I am growing fond of my evening routine lately: tidying the table, making chamomile tea, reading ten "
            "minutes of tafsir, and dimming the lights before Isha. Looking around my room tonight, I felt genuine "
            "gratitude for three simple comforts—a soft prayer rug, a warm lamp that makes dark evenings gentle, and "
            "a quiet corner to think. You do not need a grand life overhaul to feel held; small faithful habits do "
            "half the healing on their own."
        ),
    },
    {
        "date": "2026-11-25",
        "title": "Noticing How Far I Came",
        "mood": "Reflective",
        "prompt": "",
        "content": (
            "Flipped back through a couple of notes from early November and barely recognized the frantic tone I was "
            "writing in two weeks ago. The external workload has not vanished, yet my relationship to it has shifted. "
            "There is more space between a stressful thought and how I react to it. Even when restlessness pops up "
            "mid-afternoon, I remember that feelings are visitors, not permanent addresses. Grateful for the quiet "
            "resilience Allah grows inside us through hard weeks."
        ),
    },
    # Nov 26 skipped for realism
    {
        "date": "2026-11-27",
        "title": "Lightness After Jumu'ah",
        "mood": "Calm",
        "prompt": "",
        "content": (
            "Another peaceful Friday. Walked back from the masjid without headphones just listening to leaves crunch "
            "underfoot and neighborhood sounds. Spent the evening cooking dinner for myself with actual care instead "
            "of rushing through leftovers. When I slow down enough to taste my food and breathe between sentences, "
            "life feels twice as wide. Carrying this gentleness into the final stretch of the month."
        ),
    },
    {
        "date": "2026-11-28",
        "title": "Gentle Check-In",
        "mood": "Calm",
        "prompt": "What part of yourself needs more patience and gentleness today?",
        "content": (
            "A tiny spike of worry showed up around lunchtime over an upcoming presentation, and for once I caught it "
            "with humor instead of dread. I reminded myself that preparing steadily beats obsessing every single time. "
            "Practiced my slides twice, got feedback from a peer, and left it there for the day. The version of me "
            "who constantly criticizes every small flaw needs a little more patience and kindness—I am still learning, "
            "and that is completely allowed."
        ),
    },
    {
        "date": "2026-11-29",
        "title": "Gratitude for Family Anchors",
        "mood": "Grateful",
        "prompt": "",
        "content": (
            "Spent an hour on a family call tonight while everyone talked over each other about upcoming winter plans "
            "and recipes. My nephew insisted on showing me every single drawing in his notebook on camera. It was "
            "chaotic in the best possible way and left me smiling long after hanging up. Even on busy study weeks, "
            "staying tethered to the people who love you keeps everything else in its proper size."
        ),
    },
    {
        "date": "2026-11-30",
        "title": "Closing November With Thanks",
        "mood": "Grateful",
        "prompt": "Reflect on a hardship that eventually revealed unexpected goodness or strength within you.",
        "content": (
            "Last day of November. Looking back, the middle of the month really squeezed me—heavy deadlines, tired "
            "mornings, and a couple of nights where everything felt too much. Yet coming out the other side, I can "
            "see what that stretch taught me: to ask for help sooner, protect prayer and sleep, and speak to myself "
            "like someone I care about. Alhamdulillah for both the ease and the pressure that shaped a steadier heart."
        ),
    },
    {
        "date": "2026-12-01",
        "title": "December Morning Stillness",
        "mood": "Peaceful",
        "prompt": "",
        "content": (
            "First day of December felt crisp and unhurried. Woke up for Fajr, read a page of Quran while the sky "
            "turned pale blue, and felt a quiet readiness for the final month of the year. My to-do list is still "
            "full, yet there is none of that frantic buzz behind my eyes anymore. I want December to be defined by "
            "presence—doing good work during work hours, then actually putting it down when evening arrives."
        ),
    },
    # Dec 2 skipped for realism
    {
        "date": "2026-12-03",
        "title": "Remembering What Matters",
        "mood": "Grateful",
        "prompt": "Reflect on the verse: 'Unquestionably, by the remembrance of Allah hearts are assured.' (13:28). What brings your heart stillness?",
        "content": (
            "Had a long day wrapping up project reviews, and still walked away feeling remarkably steady. Between tasks "
            "I kept coming back to quiet dhikr—SubhanAllah, Alhamdulillah, Allahu Akbar—just anchoring the mind whenever "
            "it started wandering ahead. It really is true that remembrance settles the heart in a way nothing external "
            "can imitate. Finished everything on time, had dinner with a friend, and felt deeply grateful."
        ),
    },
    {
        "date": "2026-12-04",
        "title": "Trusting the Pace Ahead",
        "mood": "Hopeful",
        "prompt": "",
        "content": (
            "Presentation went smoothly today! All that steady preparation paid off, and I actually enjoyed answering "
            "questions afterward instead of freezing up. Celebrating that quietly tonight without immediately jumping "
            "to the next worry. Stepping back over the last five weeks, I can genuinely see myself growing calmer, "
            "kinder under pressure, and more anchored in prayer. Looking forward to wrapping up the week on a gentle note."
        ),
    },
    {
        "date": "2026-12-05",
        "title": "Grounded and Enough",
        "mood": "Content",
        "prompt": "",
        "content": (
            "Saturday felt warm and unhurried from start to finish. Cleaned up my desk, called Ammi to share the good "
            "news about yesterday's presentation, and spent the afternoon reading in a sunny spot by the window. "
            "There is a quiet contentment in knowing you showed up honestly through a demanding season and came through "
            "with your heart intact. Alhamdulillah for steadiness, family, and the small sanctuary of reflection."
        ),
    },
]


def build_journal_entries() -> List[Dict[str, str]]:
    """Build deterministic journal entries with validated word counts (40-200 words)."""
    rng = random.Random(RNG_SEED + 77)
    entries: List[Dict[str, str]] = []

    for item in JOURNAL_DATA:
        wc = len(item["content"].split())
        assert 40 <= wc <= 200, f"Journal entry {item['date']} word count {wc} outside 40-200"
        assert item["mood"] in JOURNAL_MOOD_OPTIONS, f"Invalid journal mood: {item['mood']}"

        day_dt = datetime.strptime(item["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        hour = rng.randint(14, 18)  # 19:00-23:59 PKT (evening reflection)
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)
        created_at = day_dt.replace(hour=hour, minute=minute, second=second).isoformat()

        entries.append({
            "title": item["title"],
            "content": item["content"],
            "mood": item["mood"],
            "prompt": item["prompt"],
            "created_at": created_at,
            "updated_at": created_at,
        })

    return entries


# ─────────────────────────────────────────────────────────────────────────────
# USER LOOKUP (NEVER INVENT AN ID)
# ─────────────────────────────────────────────────────────────────────────────

def resolve_target_user(email: str) -> Tuple[str, Dict[str, Any]]:
    """
    Query Supabase (if configured) and/or sakina.db for the real user row matching email.
    Stops with a clear error if not found.
    """
    target_lower = email.strip().lower()

    if database.is_supabase_configured():
        client = database.get_supabase_client()
        if not client:
            raise RuntimeError("Supabase is configured in .env, but client initialization failed.")
        res = (
            client.table("users")
            .select("user_id, email, name, picture, created_at, deleted_at")
            .ilike("email", target_lower)
            .is_("deleted_at", "null")
            .limit(1)
            .execute()
        )
        if res.data:
            row = dict(res.data[0])
            return row["user_id"], row

    # Check local SQLite fallback
    if os.path.exists(database.DB_PATH):
        conn = database.get_db()
        row = conn.execute(
            "SELECT user_id, email, name, picture, created_at, deleted_at FROM users "
            "WHERE lower(email) = lower(?) AND deleted_at IS NULL LIMIT 1",
            (target_lower,),
        ).fetchone()
        conn.close()
        if row:
            d = dict(row)
            return d["user_id"], d

    raise SystemExit(
        f"ERROR: No active user row found for '{email}' in Supabase or sakina.db.\n"
        "Please sign in once in the Sakina app with Google first, then re-run this script."
    )


def ensure_sqlite_user(user_row: Dict[str, Any]) -> None:
    """Ensure the real authenticated user row exists in sakina.db so SQLite FKs pass."""
    database.init_db()
    conn = database.get_db()
    conn.execute(
        """
        INSERT INTO users (user_id, email, name, picture, created_at, deleted_at)
        VALUES (?, ?, ?, ?, ?, NULL)
        ON CONFLICT(user_id) DO UPDATE SET
            email = excluded.email,
            name = excluded.name,
            picture = excluded.picture,
            deleted_at = NULL
        """,
        (
            user_row["user_id"],
            user_row["email"],
            user_row.get("name") or "",
            user_row.get("picture") or "",
            user_row.get("created_at") or datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# SEED / CLEANUP / VERIFY OPERATIONS
# ─────────────────────────────────────────────────────────────────────────────

def seed_all(user_id: str, user_row: Dict[str, Any]) -> None:
    mood_entries = build_mood_entries()
    journal_entries = build_journal_entries()

    # 1. Local SQLite (sakina.db)
    ensure_sqlite_user(user_row)
    conn = database.get_db()
    existing_sqlite_mood_ts = {
        r["timestamp"]
        for r in conn.execute("SELECT timestamp FROM mood_logs WHERE user_id = ?", (user_id,)).fetchall()
    }
    sqlite_mood_inserted = 0
    for m in mood_entries:
        if m["timestamp"] in existing_sqlite_mood_ts:
            continue
        conn.execute(
            "INSERT INTO mood_logs (user_id, timestamp, state, intensity, note) VALUES (?, ?, ?, ?, ?)",
            (user_id, m["timestamp"], m["state"], m["intensity"], database.encrypt_field(m["note"])),
        )
        sqlite_mood_inserted += 1

    existing_sqlite_journal_ts = {
        r["created_at"]
        for r in conn.execute("SELECT created_at FROM journal_entries WHERE user_id = ?", (user_id,)).fetchall()
    }
    sqlite_journal_inserted = 0
    for j in journal_entries:
        if j["created_at"] in existing_sqlite_journal_ts:
            continue
        conn.execute(
            """
            INSERT INTO journal_entries (user_id, title, content, mood, prompt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                database.encrypt_field(j["title"]),
                database.encrypt_field(j["content"]),
                j["mood"],
                database.encrypt_field(j["prompt"]),
                j["created_at"],
                j["updated_at"],
            ),
        )
        sqlite_journal_inserted += 1

    conn.commit()
    conn.close()

    # 2. Supabase (if configured)
    sb_mood_inserted = 0
    sb_journal_inserted = 0
    if database.is_supabase_configured():
        client = database.get_supabase_client()
        if client:
            existing_sb_mood = (
                client.table("mood_logs").select("timestamp").eq("user_id", user_id).execute().data or []
            )
            existing_sb_mood_ts = {r["timestamp"] for r in existing_sb_mood}
            mood_payload = [
                {
                    "user_id": user_id,
                    "timestamp": m["timestamp"],
                    "state": m["state"],
                    "intensity": m["intensity"],
                    "note": database.encrypt_field(m["note"]),
                }
                for m in mood_entries
                if m["timestamp"] not in existing_sb_mood_ts
            ]
            if mood_payload:
                client.table("mood_logs").insert(mood_payload).execute()
                sb_mood_inserted = len(mood_payload)

            existing_sb_journal = (
                client.table("journal_entries").select("created_at").eq("user_id", user_id).execute().data or []
            )
            existing_sb_journal_ts = {r["created_at"] for r in existing_sb_journal}
            journal_payload = [
                {
                    "user_id": user_id,
                    "title": database.encrypt_field(j["title"]),
                    "content": database.encrypt_field(j["content"]),
                    "mood": j["mood"],
                    "prompt": database.encrypt_field(j["prompt"]),
                    "created_at": j["created_at"],
                    "updated_at": j["updated_at"],
                }
                for j in journal_entries
                if j["created_at"] not in existing_sb_journal_ts
            ]
            if journal_payload:
                client.table("journal_entries").insert(journal_payload).execute()
                sb_journal_inserted = len(journal_payload)

    # 3. Legacy MCP mood_log.json (idempotent merge by (timestamp, state))
    existing_json: List[Dict[str, Any]] = []
    if os.path.exists(MOOD_LOG_FILE):
        try:
            with open(MOOD_LOG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    existing_json = loaded
        except Exception:
            existing_json = []

    seen_keys = {(item.get("timestamp"), item.get("state")) for item in existing_json if isinstance(item, dict)}
    json_added = 0
    for m in mood_entries:
        key = (m["timestamp"], m["state"])
        if key not in seen_keys:
            existing_json.append({
                "timestamp": m["timestamp"],
                "state": m["state"],
                "intensity": m["intensity"],
                "note": m["note"],
            })
            seen_keys.add(key)
            json_added += 1

    existing_json.sort(key=lambda item: item.get("timestamp", ""))
    with open(MOOD_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(existing_json, f, indent=2)

    print(f"Target user: {user_row.get('name')} <{user_row.get('email')}> (user_id={user_id})")
    print(f"SQLite (sakina.db): +{sqlite_mood_inserted} mood_logs, +{sqlite_journal_inserted} journal_entries")
    if database.is_supabase_configured():
        print(f"Supabase:           +{sb_mood_inserted} mood_logs, +{sb_journal_inserted} journal_entries")
    print(f"mood_log.json:      +{json_added} entries (total={len(existing_json)})")


def cleanup_all(user_id: str) -> None:
    mood_ts = {m["timestamp"] for m in build_mood_entries()}
    journal_ts = {j["created_at"] for j in build_journal_entries()}

    # 1. SQLite
    sqlite_mood_del = 0
    sqlite_journal_del = 0
    if os.path.exists(database.DB_PATH):
        conn = database.get_db()
        if mood_ts:
            placeholders = ",".join("?" for _ in mood_ts)
            cur = conn.execute(
                f"DELETE FROM mood_logs WHERE user_id = ? AND timestamp IN ({placeholders})",
                [user_id, *mood_ts],
            )
            sqlite_mood_del = cur.rowcount
        if journal_ts:
            placeholders = ",".join("?" for _ in journal_ts)
            cur = conn.execute(
                f"DELETE FROM journal_entries WHERE user_id = ? AND created_at IN ({placeholders})",
                [user_id, *journal_ts],
            )
            sqlite_journal_del = cur.rowcount
        conn.commit()
        conn.close()

    # 2. Supabase
    sb_mood_del = 0
    sb_journal_del = 0
    if database.is_supabase_configured():
        client = database.get_supabase_client()
        if client:
            res_m = (
                client.table("mood_logs")
                .delete()
                .eq("user_id", user_id)
                .in_("timestamp", list(mood_ts))
                .execute()
            )
            sb_mood_del = len(res_m.data or [])
            res_j = (
                client.table("journal_entries")
                .delete()
                .eq("user_id", user_id)
                .in_("created_at", list(journal_ts))
                .execute()
            )
            sb_journal_del = len(res_j.data or [])

    # 3. mood_log.json
    json_removed = 0
    if os.path.exists(MOOD_LOG_FILE):
        try:
            with open(MOOD_LOG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                kept = [item for item in data if item.get("timestamp") not in mood_ts]
                json_removed = len(data) - len(kept)
                with open(MOOD_LOG_FILE, "w", encoding="utf-8") as f:
                    json.dump(kept, f, indent=2)
        except Exception:
            pass

    print(f"Cleanup complete for user_id={user_id}:")
    print(f"  SQLite:        -{sqlite_mood_del} mood_logs, -{sqlite_journal_del} journal_entries")
    if database.is_supabase_configured():
        print(f"  Supabase:      -{sb_mood_del} mood_logs, -{sb_journal_del} journal_entries")
    print(f"  mood_log.json: -{json_removed} entries")


def verify_all(user_id: str) -> None:
    print(f"\n=== Verification for user_id={user_id} ===")

    # SQLite verification
    if os.path.exists(database.DB_PATH):
        conn = database.get_db()
        m_rows = conn.execute(
            "SELECT * FROM mood_logs WHERE user_id = ? ORDER BY timestamp ASC", (user_id,)
        ).fetchall()
        j_rows = conn.execute(
            "SELECT * FROM journal_entries WHERE user_id = ? ORDER BY created_at ASC", (user_id,)
        ).fetchall()
        conn.close()
        m_dates = sorted({r["timestamp"][:10] for r in m_rows})
        j_dates = sorted({r["created_at"][:10] for r in j_rows})
        print(
            f"[SQLite]   mood_logs={len(m_rows)} (days={len(m_dates)}, {m_dates[0] if m_dates else None}..{m_dates[-1] if m_dates else None}), "
            f"journal_entries={len(j_rows)} (days={len(j_dates)}, {j_dates[0] if j_dates else None}..{j_dates[-1] if j_dates else None})"
        )

    # Supabase verification (via database.py public readers to verify decryption too)
    if database.is_supabase_configured():
        all_moods = database.get_all_mood_logs(user_id)
        all_journals = database.get_journal_entries(user_id, limit=200)
        m_dates = sorted({r["timestamp"][:10] for r in all_moods})
        j_dates = sorted({r["created_at"][:10] for r in all_journals})
        noted = sum(1 for r in all_moods if r.get("note"))
        print(
            f"[Supabase] mood_logs={len(all_moods)} (days={len(m_dates)}, {m_dates[0] if m_dates else None}..{m_dates[-1] if m_dates else None}, "
            f"with_notes={noted}/{len(all_moods)}), "
            f"journal_entries={len(all_journals)} (days={len(j_dates)}, {j_dates[0] if j_dates else None}..{j_dates[-1] if j_dates else None})"
        )
        if all_moods:
            print("\nSample mood entries (decrypted):")
            for sample in (all_moods[0], all_moods[len(all_moods) // 2], all_moods[-1]):
                print(
                    f"  - {sample['timestamp']} | {sample['state']} ({sample['intensity']}/10) | note={sample.get('note')!r}"
                )
        if all_journals:
            print("\nSample journal entries (decrypted):")
            for sample in (all_journals[-1], all_journals[len(all_journals) // 2], all_journals[0]):
                wc = len(sample["content"].split())
                print(
                    f"  - {sample['created_at'][:10]} | {sample['mood']} | {sample['title']!r} ({wc} words)"
                )

    # mood_log.json verification
    if os.path.exists(MOOD_LOG_FILE):
        with open(MOOD_LOG_FILE, "r", encoding="utf-8") as f:
            j_data = json.load(f)
        dates = sorted({item["timestamp"][:10] for item in j_data})
        print(f"\n[JSON]     mood_log.json={len(j_data)} entries (days={len(dates)}, {dates[0] if dates else None}..{dates[-1] if dates else None})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed synthetic Sakina demo data.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verify", action="store_true", help="Verify seeded data and print samples.")
    group.add_argument("--cleanup", action="store_true", help="Remove seeded demo data.")
    args = parser.parse_args()

    user_id, user_row = resolve_target_user(TARGET_EMAIL)

    if args.cleanup:
        cleanup_all(user_id)
    elif args.verify:
        verify_all(user_id)
    else:
        seed_all(user_id, user_row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
