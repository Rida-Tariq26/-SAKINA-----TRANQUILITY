import os
os.environ["OTEL_SDK_DISABLED"] = "true"

import asyncio
import requests
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from model_config import get_primary_model, get_auxiliary_model

load_dotenv()

APP_NAME = "SakinaDhikr"
USER_ID = "default_user"

# ─────────────────────────────────────────────
# SECTION 1: STATIC DHIKR TABLE
# Each entry: (arabic, transliteration, translation, reference, repetitions)
# ─────────────────────────────────────────────

DHIKR_TABLE = {
    "anxiety": [
        (
            "حَسْبُنَا اللَّهُ وَنِعْمَ الْوَكِيلُ",
            "Hasbunallahu wa ni'mal wakeel",
            "Allah is sufficient for us, and He is the best disposer of affairs.",
            "Quran 3:173 — recited by Ibrahim (AS) and the Companions in moments of fear",
            "100x or as needed"
        ),
        (
            "لَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِاللَّهِ",
            "La hawla wa la quwwata illa billah",
            "There is no power nor strength except with Allah.",
            "Sahih Bukhari 6384 — described as a treasure from the treasures of Jannah",
            "As often as possible"
        ),
        (
            "اللَّهُ اللَّهُ رَبِّي لَا أُشْرِكُ بِهِ شَيْئًا",
            "Allahu Allahu Rabbi, la ushriku bihi shay'a",
            "Allah, Allah is my Lord, I associate nothing with Him.",
            "Sunan Abi Dawud 1525, Sunan Ibn Majah 3882 — taught by the Prophet ﷺ for severe distress and anxious worry",
            "Repeat slowly 7x with focused awareness"
        ),
        (
            "اللَّهُمَّ رَحْمَتَكَ أَرْجُو فَلَا تَكِلْنِي إِلَى نَفْسِي طَرْفَةَ عَيْنٍ، وَأَصْلِحْ لِي شَأْنِي كُلَّهُ، لَا إِلَهَ إِلَّا أَنْتَ",
            "Allahumma rahmataka arju fala takilni ila nafsi tarfata 'ayn, wa aslih li sha'ni kullah, la ilaha illa Ant",
            "O Allah, it is Your mercy I anticipate; do not leave me to myself even for the blink of an eye, and set right all my affairs for me. There is no deity except You.",
            "Sunan Abi Dawud 5090, Musnad Ahmad 20430 — the supplication of the distressed (Da'awat al-Makroob)",
            "3x in the morning and evening, or whenever anxiety rises"
        ),
        (
            "فَسَيَكْفِيكَهُمُ اللَّهُ ۚ وَهُوَ السَّمِيعُ الْعَلِيمُ",
            "Fasayakfikahumullah, wa Huwas-Sami'ul-'Alim",
            "And Allah will suffice you against them, and He is the Hearing, the Knowing.",
            "Quran 2:137 — reflective ayah of divine protection and surrender of anxiety",
            "Contemplate for 2-3 minutes, breathing out fear and breathing in reliance upon Al-Wakil"
        ),
    ],
    "grief": [
        (
            "إِنَّا لِلَّهِ وَإِنَّا إِلَيْهِ رَاجِعُونَ",
            "Inna lillahi wa inna ilayhi raji'un",
            "Indeed, to Allah we belong and to Him we shall return.",
            "Quran 2:156 — revealed for those who face loss and calamity",
            "Recite with reflection whenever grief arises"
        ),
        (
            "اللَّهُمَّ أْجُرْنِي فِي مُصِيبَتِي وَأَخْلِفْ لِي خَيْرًا مِنْهَا",
            "Allahumma ajurni fi museebati wa akhlif li khayran minha",
            "O Allah, reward me in my affliction and replace it with something better.",
            "Sahih Muslim 918 — the du'a taught for times of loss",
            "3x after reciting Inna lillahi"
        ),
        (
            "إِنَّمَا أَشْكُو بَثِّي وَحُزْنِي إِلَى اللَّهِ",
            "Innama ashku bath-thi wa huzni ilallah",
            "I only complain of my suffering and my grief to Allah.",
            "Quran 12:86 — the words of Ya'qub (AS) expressing surrender of grief to Allah alone",
            "Recite slowly, allowing grief to be held by Allah without self-judgment"
        ),
        (
            "اللَّهُمَّ اجْعَلِ الْقُرْآنَ رَبِيعَ قَلْبِي، وَنُورَ صَدْرِي، وَجَلَاءَ حُزْنِي، وَذَهَابَ هَمِّي",
            "Allahumma-j'alil-Qur'ana rabi'a qalbi, wa nura sadri, wa jala'a huzni, wa dhahaba hammi",
            "O Allah, make the Quran the spring of my heart, the light of my chest, the departure of my sorrow, and the release of my anxiety.",
            "Musnad Ahmad 3712, Sahih Ibn Hibban 972 — authenticated du'a for removal of deep sorrow",
            "Recite once with sincere reflection, inviting light into a heavy heart"
        ),
        (
            "لِلَّهِ مَا أَخَذَ وَلَهُ مَا أَعْطَى وَكُلُّ شَيْءٍ عِنْدَهُ بِأَجَلٍ مُسَمًّى",
            "Lillahi ma akhadha wa lahu ma a'ta, wa kullu shay'in 'indahu bi-ajalim-musamma",
            "To Allah belongs what He took, and to Him belongs what He gave, and everything with Him has an appointed time.",
            "Sahih Bukhari 1284, Sahih Muslim 923 — the Prophet ﷺ's words of solace during bereavement",
            "Reflect on divine ownership and eternal reunion whenever feelings of emptiness emerge"
        ),
    ],
    "panic": [
        (
            "اللَّهُمَّ إِنِّي أَعُوذُ بِكَ مِنَ الْهَمِّ وَالْحَزَنِ",
            "Allahumma inni a'udhu bika minal-hammi wal-hazan",
            "O Allah, I seek refuge in You from worry and grief.",
            "Sahih Bukhari 6369 — du'a of the Prophet ﷺ for acute distress",
            "Recite slowly, with deep breaths between each repetition"
        ),
        (
            "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ",
            "Subhanallahi wa bihamdihi",
            "Glory be to Allah and praise be to Him.",
            "Sahih Bukhari 6405 — described as beloved to Allah and light on the tongue",
            "100x or until heartbeat steadies"
        ),
        (
            "أَعُوذُ بِكَلِمَاتِ اللَّهِ التَّامَّاتِ مِنْ غَضَبِهِ وَعِقَابِهِ وَشَرِّ عِبَادِهِ، وَمِنْ هَمَزَاتِ الشَّيَاطِينِ وَأَنْ يَحْضُرُونِ",
            "A'udhu bi-kalimatillahi-t-tammati min ghadabihi wa 'iqabihi wa sharri 'ibadihi, wa min hamazatish-shayatini wa an yahdurun",
            "I seek refuge in the perfect words of Allah from His anger and punishment, from the evil of His servants, and from the whisperings of devils and their presence.",
            "Sunan Abi Dawud 3893, Jami' at-Tirmidhi 3528 — taught by the Prophet ﷺ for sudden panic and terrors",
            "3x while feeling your feet grounded flat against the floor"
        ),
        (
            "بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ",
            "Bismillahi-lladhi la yadurru ma'asmihi shay'un fil-ardi wa la fis-sama'i wa Huwas-Sami'ul-'Alim",
            "In the name of Allah, with Whose name nothing can cause harm in the earth nor in the heavens, and He is the All-Hearing, All-Knowing.",
            "Sunan Abi Dawud 5088, Jami' at-Tirmidhi 3388 — established refuge against sudden affliction",
            "3x with measured, calm exhalations"
        ),
        (
            "وَتَوَكَّلْ عَلَى الْحَيِّ الَّذِي لَا يَمُوتُ",
            "Wa tawakkal 'alal-Hayyil-ladhi la yamut",
            "And put your trust in the Ever-Living Who does not die.",
            "Quran 25:58 — contemplative anchor bringing the racing mind back to the eternal sustainer",
            "Recite 7x slowly, feeling Allah's presence holding you through the surge"
        ),
    ],
    "overwhelmed": [
        (
            "اللَّهُ أَكْبَرُ",
            "Allahu Akbar",
            "Allah is the Greatest.",
            "Established Sunnah — recited in every prayer and at moments of magnitude",
            "33x — grounds the heart by re-centering on Allah's greatness above all burdens"
        ),
        (
            "يَا حَيُّ يَا قَيُّومُ بِرَحْمَتِكَ أَسْتَغِيثُ",
            "Ya Hayyu Ya Qayyum, bi rahmatika astaghith",
            "O Ever-Living, O Self-Sustaining — I seek help through Your mercy.",
            "Jami' at-Tirmidhi 3524 — recommended by the Prophet ﷺ for times of distress",
            "Recite as needed, especially before commencing demanding tasks"
        ),
        (
            "اللَّهُمَّ لَا سَهْلَ إِلَّا مَا جَعَلْتَهُ سَهْلًا، وَأَنْتَ تَجْعَلُ الْحَزْنَ إِذَا شِئْتَ سَهْلًا",
            "Allahumma la sahla illa ma ja'altahu sahla, wa Anta taj'alul-hazna idha shi'ta sahla",
            "O Allah, there is no ease except that which You make easy, and You make hardship easy if You will.",
            "Sahih Ibn Hibban 974, Al-Bayhaqi in As-Sunan al-Kubra — authentic prayer for overwhelming situations",
            "Recite 3x before tackling tasks or when pressure mounts"
        ),
        (
            "لَا إِلَٰهَ إِلَّا أَنْتَ سُبْحَانَكَ إِنِّي كُنْتُ مِنَ الظَّالِمِينَ",
            "La ilaha illa Anta subhanaka inni kuntu minaz-zalimin",
            "There is no deity except You; exalted are You. Indeed, I have been of the wrongdoers.",
            "Quran 21:87, Jami' at-Tirmidhi 3505 — the du'a of Dhun-Nun in darkness and distress",
            "Recite 40x or as needed to break through mental overload"
        ),
        (
            "لَا يُكَلِّفُ اللَّهُ نَفْسًا إِلَّا وُسْعَهَا",
            "La yukallifullahu nafsan illa wus'aha",
            "Allah does not burden a soul beyond that it can bear.",
            "Quran 2:286 — divine affirmation of inherent strength gifted to you",
            "Reflect on this ayah while breathing out the feeling that you cannot cope"
        ),
    ],
    "loneliness": [
        (
            "اللَّهُمَّ آنِسْ وَحْشَتِي",
            "Allahumma anis wahshati",
            "O Allah, ease my loneliness.",
            "Reported du'a of the righteous for times of isolation and solitude",
            "Recite at night or in quiet moments"
        ),
        (
            "سُبْحَانَ اللَّهِ وَالْحَمْدُ لِلَّهِ وَلَا إِلَهَ إِلَّا اللَّهُ وَاللَّهُ أَكْبَرُ",
            "Subhanallah, Alhamdulillah, La ilaha illallah, Allahu Akbar",
            "Glory be to Allah, Praise be to Allah, There is no god but Allah, Allah is the Greatest.",
            "Sahih Muslim 2695 — the four most beloved phrases to Allah",
            "33x each — fills the heart with companionship of dhikr"
        ),
        (
            "رَبِّ لَا تَذَرْنِي فَرْدًا وَأَنْتَ خَيْرُ الْوَارِثِينَ",
            "Rabbi la tadharni fardan wa Anta khayrul-warithin",
            "My Lord, do not leave me alone, and You are the best of inheritors.",
            "Quran 21:89 — Zakariya's (AS) plea in his vulnerability and loneliness",
            "Recite 7x in sujood or during quiet evening reflection"
        ),
        (
            "رَبِّ إِنِّي لِمَا أَنْزَلْتَ إِلَيَّ مِنْ خَيْرٍ فَقِيرٌ",
            "Rabbi inni lima anzalta ilayya min khayrin faqir",
            "My Lord, indeed I am, for whatever good You would send down to me, in need.",
            "Quran 28:24 — the supplication of Musa (AS) when lonely and destitute in Madyan",
            "Recite repeatedly, knowing Allah provides companionship and provision"
        ),
        (
            "وَهُوَ مَعَكُمْ أَيْنَ مَا كُنْتُمْ",
            "Wa Huwa ma'akum ayna ma kuntum",
            "And He is with you wherever you are.",
            "Quran 57:4 — foundational verse reminding the soul of Allah's unceasing presence",
            "Meditate on this truth for 3 minutes, feeling the constant companionship of Allah"
        ),
    ],
    "guilt": [
        (
            "أَسْتَغْفِرُ اللَّهَ الْعَظِيمَ الَّذِي لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ",
            "Astaghfirullaha al-'Azeem alladhi la ilaha illa Huwa al-Hayyu al-Qayyum wa atubu ilayh",
            "I seek forgiveness from Allah the Mighty, besides Whom there is no god, the Ever-Living, the Self-Sustaining, and I turn to Him in repentance.",
            "Sunan Abi Dawud 1517, Jami' at-Tirmidhi 3577 — a means of complete forgiveness of past shortcomings",
            "3x with heartfelt sincerity"
        ),
        (
            "اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ، وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ، أَعُوذُ بِكَ مِنْ شَرِّ مَا صَنَعْتُ، أَبُوءُ لَكَ بِنِعْمَتِكَ عَلَيَّ، وَأَبُوءُ بِذَنْبِي فَاغْفِرْ لِي فَإِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ",
            "Allahumma Anta Rabbi la ilaha illa Ant, khalaqtani wa ana 'abduk, wa ana 'ala 'ahdika wa wa'dika mastata't, a'udhu bika min sharri ma sana't, abu'u laka bini'matika 'alay, wa abu'u bidhanbi faghfir li fa-innahu la yaghfirudh-dhunuba illa Ant",
            "O Allah, You are my Lord; there is no deity except You. You created me and I am Your servant, and I abide by Your covenant and promise as best I can. I seek refuge in You from the evil of what I have done. I acknowledge Your favor upon me, and I acknowledge my sin, so forgive me, for none forgives sins except You.",
            "Sahih Bukhari 6306 — the Sayyid al-Istighfar, master supplication for forgiveness",
            "Once in the morning and evening sincerely"
        ),
        (
            "رَبَّنَا ظَلَمْنَا أَنْفُسَنَا وَإِنْ لَمْ تَغْفِرْ لَنَا وَتَرْحَمْنَا لَنَكُونَنَّ مِنَ الْخَاسِرِينَ",
            "Rabbana zalamna anfusana wa illam taghfir lana wa tarhamna lanakunanna minal-khasirin",
            "Our Lord, we have wronged ourselves, and if You do not forgive us and have mercy upon us, we will surely be among the losers.",
            "Quran 7:23 — the prayer of Adam and Hawwa (AS) turning back to Allah with humility",
            "Recite 3x in sujood, relinquishing self-condemnation to Allah's vast mercy"
        ),
        (
            "أَسْتَغْفِرُ اللَّهَ وَأَتُوبُ إِلَيْهِ",
            "Astaghfirullaha wa atubu ilayh",
            "I seek the forgiveness of Allah and repent to Him.",
            "Sahih Bukhari 6307 — the Prophet ﷺ recited this more than 70 times a day",
            "100x throughout the day to cleanse lingering shame and rebuild inner peace"
        ),
        (
            "إِنَّ اللَّهَ يَغْفِرُ الذُّنُوبَ جَمِيعًا ۚ إِنَّهُ هُوَ الْغَفُورُ الرَّحِيمُ",
            "Innallaha yaghfirudh-dhunuba jami'a, innahu Huwal-Ghafurur-Rahim",
            "Indeed, Allah forgives all sins. Indeed, it is He who is the Forgiving, the Merciful.",
            "Quran 39:53 — the ultimate Quranic promise of unconditional open repentance",
            "Reflect on this verse to replace paralyzing toxic guilt with restorative tawbah"
        ),
    ],
    "restlessness": [
        (
            "أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ",
            "Ala bidhikrillahi tatma'inn al-qulub",
            "Verily, in the remembrance of Allah do hearts find rest.",
            "Quran 13:28 — not a dhikr to recite but a truth to anchor the practice",
            "Reflect on this ayah, then recite: Subhanallah 33x, Alhamdulillah 33x, Allahu Akbar 34x"
        ),
        (
            "سُبْحَانَ الْمَلِكِ الْقُدُّوسِ",
            "Subhanal-Malikil-Quddus",
            "Glory be to the Sovereign, the Most Holy.",
            "Sunan an-Nasa'i 1732, Sunan Abi Dawud 1430 — recited by the Prophet ﷺ after prayer for stillness and sacred completion",
            "3x, elongating and softening voice on the third repetition"
        ),
        (
            "سُبْحَانَ اللَّهِ ، وَالْحَمْدُ لِلَّهِ ، وَاللَّهُ أَكْبَرُ",
            "Subhanallah, Alhamdulillah, Allahu Akbar",
            "Glory be to Allah, All praise is due to Allah, Allah is the Greatest.",
            "Sahih Bukhari 3705, Sahih Muslim 2727 — taught by the Prophet ﷺ to Fatimah (RA) for restless exhaustion and overactive mind",
            "Recite slowly with deliberate breathing to settle agitation (33x, 33x, 34x)"
        ),
        (
            "اللَّهُمَّ إِنِّي أَسْأَلُكَ نَفْسًا بِكَ مُطْمَئِنَّةً، تُؤْمِنُ بِلِقَائِكَ، وَتَرْضَى بِقَضَائِكَ، وَتَقْنَعُ بِعَطَائِكَ",
            "Allahumma inni as'aluka nafsan bika mutma'innah, tu'minu bi-liqa'ik, wa tarda bi-qada'ik, wa taqna'u bi-'ata'ik",
            "O Allah, I ask You for a soul at rest with You, that believes in meeting You, is pleased with Your decree, and is content with Your provision.",
            "Al-Mu'jam al-Kabir of At-Tabarani 8087 (graded Hasan by Al-Albani in Sahih al-Jami' 1267)",
            "3x when restlessness or nervous energy clouds focus"
        ),
        (
            "هُوَ الَّذِي أَنْزَلَ السَّكِينَةَ فِي قُلُوبِ الْمُؤْمِنِينَ لِيَزْدَادُوا إِيمَانًا مَعَ إِيمَانِهِمْ",
            "Huwal-ladhi anzalas-sakinata fi qulubil-mu'minina liyazdadu imanam-ma'a imanihim",
            "It is He who sent down tranquility (sakina) into the hearts of the believers that they would add faith to their faith.",
            "Quran 48:4 — the root Quranic promise of divine stillness (Sakina)",
            "Sit quietly, breathe deeply, and invite Sakina into your racing heart"
        ),
    ],
    "hopelessness": [
        (
            "لَا تَقْنَطُوا مِن رَّحْمَةِ اللَّهِ",
            "La taqnatu min rahmatillah",
            "Do not despair of the mercy of Allah.",
            "Quran 39:53 — a direct address to those who feel lost",
            "Recite slowly and reflect on each word"
        ),
        (
            "اللَّهُمَّ رَحْمَتَكَ أَرْجُو",
            "Allahumma rahmataka arju",
            "O Allah, it is Your mercy that I hope for.",
            "Sunan Abi Dawud 5090 — du'a taught for moments of despair",
            "Recite before sleep and upon waking"
        ),
        (
            "فَصَبْرٌ جَمِيلٌ ۖ عَسَى اللَّهُ أَنْ يَأْتِيَنِي بِهِمْ جَمِيعًا",
            "Fa sabrun jamil, 'asallahu an ya'tiyani bihim jami'a",
            "So patience is most fitting. Perhaps Allah will bring them all to me.",
            "Quran 12:83 — the enduring hope of Ya'qub (AS) after years of heartbreak",
            "Recite slowly when tempted to give up on life or prayers"
        ),
        (
            "يَا حَيُّ يَا قَيُّومُ، لَا إِلَهَ إِلَّا أَنْتَ، بِرَحْمَتِكَ أَسْتَغِيثُ",
            "Ya Hayyu Ya Qayyum, la ilaha illa Ant, bi-rahmatika astaghith",
            "O Ever-Living, O Self-Sustaining, there is no deity but You, by Your mercy I seek assistance.",
            "Mustadrak al-Hakim 1/545, authenticated by Al-Dhahabi — prayer of reliance when self-efficacy feels depleted",
            "Recite 7x slowly, placing all burdens into His living care"
        ),
        (
            "أَلَا إِنَّ نَصْرَ اللَّهِ قَرِيبٌ",
            "Ala inna nasrallahi qarib",
            "Unquestionably, the help of Allah is near.",
            "Quran 2:214 — revealed when believers were shaken and asked when relief would come",
            "Repeat like a comforting breath, anchoring in the certainty of coming relief"
        ),
    ],
    "gratitude": [
        (
            "الْحَمْدُ لِلَّهِ الَّذِي بِنِعْمَتِهِ تَتِمُّ الصَّالِحَاتُ",
            "Alhamdulillahil-ladhi bini'matihi tatimmus-salihat",
            "All praise is due to Allah, by whose favor good deeds are completed.",
            "Sunan Ibn Majah 3803 — recommended upon witnessing or receiving something pleasing",
            "Recite whenever gratitude arises, especially after good news"
        ),
        (
            "اللَّهُمَّ أَعِنِّي عَلَى ذِكْرِكَ وَشُكْرِكَ وَحُسْنِ عِبَادَتِكَ",
            "Allahumma a'inni 'ala dhikrika wa shukrika wa husni 'ibadatik",
            "O Allah, help me to remember You, to thank You, and to worship You in the best manner.",
            "Sunan Abi Dawud 1522 — taught by the Prophet ﷺ to Mu'adh ibn Jabal",
            "After each of the five daily prayers"
        ),
        (
            "رَبِّ أَوْزِعْنِي أَنْ أَشْكُرَ نِعْمَتَكَ الَّتِي أَنْعَمْتَ عَلَيَّ وَعَلَىٰ وَالِدَيَّ وَأَنْ أَعْمَلَ صَالِحًا تَرْضَاهُ",
            "Rabbi awzi'ni an ashkura ni'matakal-lati an'amta 'alayya wa 'ala walidayya wa an a'mala salihan tardah",
            "My Lord, enable me to be grateful for Your favor which You have bestowed upon me and upon my parents and to do righteous deeds that please You.",
            "Quran 27:19 — the prophetic supplication for conscious, intergenerational gratitude",
            "Recite after morning reflection or when contemplating life's gifts"
        ),
        (
            "اللَّهُمَّ مَا أَصْبَحَ بِي مِنْ نِعْمَةٍ أَوْ بِأَحَدٍ مِنْ خَلْقِكَ، فَمِنْكَ وَحْدَكَ لَا شَرِيكَ لَكَ، فَلَكَ الْحَمْدُ وَلَكَ الشُّكْرُ",
            "Allahumma ma asbaha bi min ni'matin aw bi-ahadin min khalqika, fa-minka wahdaka la sharika lak, falakal-hamdu wa lakash-shukr",
            "O Allah, whatever blessing I or any of Your creation awaken with, is from You alone, without partner; to You belongs all praise and to You belongs all thanks.",
            "Sunan Abi Dawud 5073 — whoever recites this in the morning has fulfilled the gratitude of that day",
            "Once every morning (or substituting 'ma amsa' in the evening)"
        ),
        (
            "لَئِنْ شَكَرْتُمْ لَأَزِيدَنَّكُمْ",
            "La'in shakartum la-azidannakum",
            "If you are grateful, I will surely increase you.",
            "Quran 14:7 — divine law connecting gratitude to abundance and psychological peace",
            "Reflect on 3 distinct, specific favors in your life today while reciting"
        ),
    ],
    "calm": [
        (
            "يَا أَيَّتُهَا النَّفْسُ الْمُطْمَئِنَّةُ ارْجِعِي إِلَى رَبِّكِ رَاضِيَةً مَرْضِيَّةً",
            "Ya ayyatuha an-nafsu al-mutma'innah, irji'i ila Rabbiki radiyatan mardiyyah",
            "O reassured soul, return to your Lord, well-pleased and pleasing to Him.",
            "Quran 89:27-28 — describing the soul at rest through remembrance",
            "Recite slowly and reflect, especially in quiet moments"
        ),
        (
            "رَبِّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي",
            "Rabbi ishrah li sadri wa yassir li amri",
            "My Lord, expand for me my chest and ease my task for me.",
            "Quran 20:25-26 — the du'a of Musa (AS) for calm and ease",
            "Recite before or during moments requiring steadiness"
        ),
        (
            "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ",
            "Allahumma inni as'alukal-'afwa wal-'afiyata fid-dunya wal-akhirah",
            "O Allah, I ask You for forgiveness and well-being (peace, serenity, and safety) in this world and the Hereafter.",
            "Sunan Abi Dawud 5074, Sunan Ibn Majah 3871 — foundational morning/evening du'a for complete inner peace",
            "3x morning and evening"
        ),
        (
            "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ",
            "Subhanallahi wa bihamdihi, Subhanallahil-'Azeem",
            "Glory be to Allah and His is the praise, Glory be to Allah the Supreme.",
            "Sahih Bukhari 6682 — two phrases light on the tongue, heavy on the scales, beloved to the Most Merciful",
            "33x in a quiet space with steady, slow breathing"
        ),
        (
            "أَلَمْ نَشْرَحْ لَكَ صَدْرَكَ",
            "Alam nashrah laka sadrak",
            "Did We not expand for you your breast?",
            "Quran 94:1 — reminder of Allah lifting heavy burdens from the heart",
            "Recite Surah Ash-Sharh slowly with deep abdominal breaths to open physical and spiritual ease"
        ),
    ],
    "contentment": [
        (
            "رَضِيتُ بِاللَّهِ رَبًّا وَبِالْإِسْلَامِ دِينًا وَبِمُحَمَّدٍ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ نَبِيًّا",
            "Radhitu billahi Rabban, wa bil-Islami dinan, wa bi-Muhammadin sallallahu 'alayhi wa sallam nabiyya",
            "I am pleased with Allah as my Lord, Islam as my religion, and Muhammad ﷺ as my Prophet.",
            "Sunan Abi Dawud 5072",
            "3x, morning and evening"
        ),
        (
            "اللَّهُمَّ قَنِّعْنِي بِمَا رَزَقْتَنِي، وَبَارِكْ لِي فِيهِ، وَاخْلُفْ عَلَى كُلِّ غَائِبَةٍ لِي بِخَيْرٍ",
            "Allahumma qanni'ni bima razaqtani, wa barik li fih, wakhluf 'ala kulli gha'ibatin li bi-khayr",
            "O Allah, make me content with what You have provided me, bless it for me, and replace every lost thing for me with good.",
            "Al-Adab al-Mufrad 643 (graded Sahih by Al-Albani) — du'a of Ibn Abbas (RA) for true contentment (qana'ah)",
            "Recite when reflecting on your blessings and letting go of comparison"
        ),
        (
            "اللَّهُمَّ إِنِّي أَسْأَلُكَ الرِّضَا بَعْدَ الْقَضَاءِ ، وَبَرْدَ الْعَيْشِ بَعْدَ الْمَوْتِ",
            "Allahumma inni as'alukar-rida ba'dal-qada', wa bardal-'ayshi ba'dal-mawt",
            "O Allah, I ask You for contentment after decree, and the coolness of life after death.",
            "Sunan an-Nasa'i 1305, Musnad Ahmad 18325 — authentic supplication of the Prophet ﷺ for heartfelt acceptance",
            "Recite 3x, feeling peace with your present circumstances"
        ),
        (
            "الْحَمْدُ لِلَّهِ عَلَى كُلِّ حَالٍ",
            "Alhamdulillah 'ala kulli hal",
            "All praise is due to Allah in every circumstance.",
            "Sunan Ibn Majah 3803 — recited by the Prophet ﷺ in all varying conditions of life",
            "Recite sincerely to center the heart above fluctuations of circumstance"
        ),
        (
            "وَلَسَوْفَ يُعْطِيكَ رَبُّكَ فَتَرْضَىٰ",
            "Wa lasawfa yu'tika Rabbuka fatarda",
            "And your Lord will give you, and you will be satisfied.",
            "Quran 93:5 — soothing divine reassurance that satisfaction and honor await the enduring heart",
            "Sit with this ayah and let the feeling of scarcity dissolve into trust"
        ),
    ],
    "hope": [
        (
            "حَسْبِيَ اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ",
            "Hasbiyallahu la ilaha illa huwa, 'alayhi tawakkaltu",
            "Allah is sufficient for me; there is no deity except Him. Upon Him I have relied.",
            "Quran 9:129 — also recommended 7x morning and evening per Sunan Abi Dawud 5081",
            "7x morning and evening"
        ),
        (
            "وَلَا تَيْأَسُوا مِن رَّوْحِ اللَّهِ إِنَّهُ لَا يَيْأَسُ مِن رَّوْحِ اللَّهِ إِلَّا الْقَوْمُ الْكَافِرُونَ",
            "Wa la tay'asu min rawhillah, innahu la yay'asu min rawhillahi illal qawmul kafirun",
            "And despair not of relief from Allah, for none despairs of relief from Allah except the disbelieving people.",
            "Quran 12:87 — Ya'qub (AS) instructing his sons never to lose hope",
            "Reflect and recite when you need a reminder to hold on"
        ),
        (
            "اللَّهُمَّ إِنِّي أَسْأَلُكَ حُسْنَ الظَّنِّ بِكَ، وَصِدْقَ التَّوَكُّلِ عَلَيْكَ",
            "Allahumma inni as'aluka husnaz-zanni bik, wa sidqat-tawakkuli 'alayk",
            "O Allah, I ask You for the best expectations of You, and true reliance upon You.",
            "Musannaf Ibn Abi Shaybah 29774, Bayhaqi in Shu'ab al-Iman — the prayer for upright hope (husn az-zann)",
            "Recite 3x when envisioning your tomorrow"
        ),
        (
            "يَا حَيُّ يَا قَيُّومُ بِرَحْمَتِكَ أَسْتَغِيثُ ، أَصْلِحْ لِي شَأْنِي كُلَّهُ",
            "Ya Hayyu Ya Qayyum, bi-rahmatika astaghith, aslih li sha'ni kullah",
            "O Ever-Living, O Self-Sustaining, through Your mercy I seek aid; rectify for me all my affairs.",
            "Mustadrak al-Hakim 2000, Sunan an-Nasa'i in Al-Kubra 10405 — authentic morning du'a radiating hope",
            "Recite each morning to start the day with renewed optimism"
        ),
        (
            "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا ، إِنَّ مَعَ الْعُسْرِ يُسْرًا",
            "Fa inna ma'al-'usri yusra, inna ma'al-'usri yusra",
            "For indeed, with hardship [will be] ease. Indeed, with hardship [will be] ease.",
            "Quran 94:5-6 — eternal Quranic guarantee that ease accompanies every struggle",
            "Reflect on how ease is woven into current hardship; recite 7x with an open heart"
        ),
    ],
}

# ─────────────────────────────────────────────
# SECTION 2: STATIC CLINICAL & SCIENTIFIC PRACTICES TABLE (MODE 3)
# ─────────────────────────────────────────────

SECULAR_TABLE = {
    "anxiety": [
        (
            "4-7-8 Breathing",
            "Inhale for 4 counts, hold for 7, exhale slowly for 8.",
            "Activates the parasympathetic nervous system, reducing the physiological stress response.",
            "Developed by Dr. Andrew Weil; supported by research on slow-paced breathing and HRV"
        ),
        (
            "Cognitive Defusion (ACT)",
            "Notice the anxious thought and label it: 'I'm having the thought that...'",
            "Creates distance between you and the thought, reducing its emotional grip without suppressing it.",
            "Acceptance and Commitment Therapy — Hayes et al., 2006"
        ),
        (
            "Physiological Sigh",
            "Take two quick inhales through your nose (one deep, followed immediately by a sharp top-off), then a long, slow sigh exhale through your mouth. Repeat 3-5 times.",
            "Rapidly reinflates collapsed alveoli in the lungs and triggers vagal nerve signaling to immediately reduce autonomic heart rate.",
            "Balban et al., Cell Reports Medicine (2023) — Brief structured respiration study"
        ),
        (
            "Worry Postponement",
            "Set aside a designated 15-minute 'worry window' later in the day. When an anxious thought arises now, write it down and gently tell yourself: 'I will evaluate this during my worry window.'",
            "Breaks intrusive worry loops by acknowledging the concern without providing immediate cognitive reinforcement.",
            "Borkovec et al. (1983); standard cognitive-behavioral protocol for generalized anxiety"
        ),
        (
            "Cold Water Facial Immersion",
            "Dip your face in a bowl of cold water (or press a chilled gel pack against your eyes and cheekbones) for 15-30 seconds while holding your breath.",
            "Stimulates the mammalian dive reflex via the trigeminal nerve, rapidly reducing heart rate and resetting sympathetic hyperactivity.",
            "DBT TIPP skills protocol — Linehan (2014); American Journal of Physiology"
        ),
    ],
    "grief": [
        (
            "Expressive Writing",
            "Write freely about your loss for 15-20 minutes without editing or judging.",
            "Shown to reduce grief intensity and improve long-term emotional processing.",
            "Pennebaker & Beall (1986); replicated across multiple clinical studies"
        ),
        (
            "Behavioural Activation",
            "Schedule one small, meaningful activity today — even a 10-minute walk.",
            "Counters the withdrawal that deepens grief by gently re-engaging with life.",
            "Evidence-based component of CBT for depression and bereavement"
        ),
        (
            "Dual-Process Restoration Orbiting",
            "Intentionally alternate between 20 minutes of loss-orientation (honoring sorrow, feeling feelings) and 20 minutes of restoration-orientation (attending to a practical life task).",
            "Healthy grieving oscillates between confronting loss and engaging with practical living, preventing emotional exhaustion.",
            "Stroebe & Schut (1999) — The Dual Process Model of Coping with Bereavement"
        ),
        (
            "Continuing Bonds Reflection",
            "Identify one value, lesson, or meaningful habit you learned from what or whom you lost. Commit to practicing it today as a living continuation of that bond.",
            "Replaces painful finality with a supportive, internalised ongoing relationship, reducing unresolved bereavement distress.",
            "Klass, Silverman, & Nickman (1996) — Continuing Bonds Theory"
        ),
        (
            "Somatic Self-Holding",
            "Place your right hand gently over your heart and wrap your left arm across your ribcage, giving yourself a steady, warm hold for 2-3 minutes while breathing naturally.",
            "Proprioceptive touch and gentle warmth stimulate endogenous oxytocin release, offering neurological soothing during acute waves of mourning.",
            "Neff & Germer (2013); Porges (2011) — Polyvagal Theory & neuroception of safety"
        ),
    ],
    "panic": [
        (
            "5-4-3-2-1 Grounding",
            "Name 5 things you see, 4 you can touch, 3 you hear, 2 you smell, 1 you taste.",
            "Interrupts the panic feedback loop by anchoring attention to present sensory reality.",
            "Widely used in trauma-focused CBT and DBT protocols"
        ),
        (
            "Diaphragmatic Breathing",
            "Place one hand on your chest, one on your belly. Breathe so only the lower hand rises.",
            "Directly counteracts hyperventilation, the physiological driver of panic escalation.",
            "Barlow et al. — Panic Control Treatment protocol"
        ),
        (
            "Interoceptive Decatastrophizing",
            "Notice your physical sensations (racing heart, sweaty palms) and objectively state: 'My sympathetic nervous system is firing an adrenaline burst. It is uncomfortable, but it is not dangerous, and it will metabolize within minutes.'",
            "Decouples the panic escalation cycle by removing catastrophic cognitive appraisal from benign bodily arousal.",
            "Clark (1986) — A Cognitive Approach to Panic; Craske et al. (2014)"
        ),
        (
            "Isometric Muscle Clenching",
            "Firmly press your hands together in front of your chest (or press your soles flat into the floor) with 70% force for 10 seconds, then completely release. Notice the wave of relaxation.",
            "Grounds excess motor arousal through voluntary isometric resistance, engaging large motor neurons and interrupting panic dissociation.",
            "Applied Relaxation Technique — Öst (1987); Journal of Consulting and Clinical Psychology"
        ),
        (
            "Peripheral Vision Expansion",
            "Pick a point straight ahead without moving your eyes, then deliberately soften your gaze to notice everything in your far left and right peripheral vision simultaneously.",
            "Foveal tunnel vision accompanies sympathetic fight-or-flight; expanding visual field breadth shifts cortical activation toward parasympathetic states.",
            "Huberman Lab / Stanford School of Medicine — Vision-neuromodulation research"
        ),
    ],
    "overwhelmed": [
        (
            "Task Chunking",
            "Write down everything overwhelming you. Pick the single smallest next action and do only that.",
            "Reduces cognitive load by converting an abstract burden into one concrete, manageable step.",
            "GTD methodology (David Allen); supported by research on decision fatigue"
        ),
        (
            "Progressive Muscle Relaxation",
            "Tense each muscle group for 5 seconds, then release. Start from your feet upward.",
            "Releases physical tension that accumulates with overwhelm, signalling safety to the nervous system.",
            "Jacobson (1938); standard protocol in clinical anxiety treatment"
        ),
        (
            "Brain Dump & Eisenhower Filtering",
            "Write down every uncompleted item in your mind onto blank paper. Cross out anything you cannot directly influence today, and circle only the single most time-critical item.",
            "Offloads working memory from the prefrontal cortex onto external media, drastically reducing cognitive load and executive fatigue.",
            "Sweller (1988) — Cognitive Load Theory; Baddeley (2000)"
        ),
        (
            "Sensory Gating Reset",
            "Dim the lights, turn off screen audio, and sit in silence or listen to steady ambient brown noise for 5 minutes with closed eyes.",
            "Reduces thalamic sensory gating overload, allowing the central nervous system to recover from excessive environmental stimuli.",
            "Boutros et al. (1999); Journal of Psychophysiology on Sensory Overload"
        ),
        (
            "The 2-Minute Rule",
            "If a subtask takes less than 2 minutes to complete, do it immediately; if it takes longer, schedule it for a later block and dismiss it from active memory.",
            "Prevents micro-decision accumulation from draining prefrontal glucose and executive capacity.",
            "Baumeister et al. (1998) — Ego Depletion and Self-Control Strength"
        ),
    ],
    "loneliness": [
        (
            "Behavioural Scheduling",
            "Send one message to someone you care about today — it doesn't need to be deep.",
            "Loneliness is reinforced by withdrawal; one small social act interrupts the cycle.",
            "CBT for social anxiety and depression; Cacioppo & Patrick (2008) — Loneliness research"
        ),
        (
            "Self-Compassion Practice",
            "Place your hand on your heart and say: 'This is hard. I am not alone in feeling this.'",
            "Activates the self-soothing system, reducing the shame that often amplifies loneliness.",
            "Kristin Neff — Self-Compassion Scale research, 2003+"
        ),
        (
            "Micro-Connections Practice",
            "Initiate one low-stakes micro-interaction today: warmly thank a service worker, smile at a neighbor, or leave a genuine kind comment on a friend's post.",
            "Weak-tie social interactions trigger dopamine and serotonin pathways, significantly reducing perceived isolation without triggering social exhaustion.",
            "Sandstrom & Dunn (2014) — Social Psychological and Personality Science"
        ),
        (
            "Loving-Kindness (Metta) Projection",
            "Close your eyes and mentally send three wishes ('May you be peaceful, may you be safe, may you be free from pain') first to someone you appreciate, then to yourself, then outward.",
            "Activates neural circuitry involved in social affiliation and empathy, dampening the pain matrix associated with loneliness.",
            "Fredrickson et al. (2008) — Open Hearts Build Lives; Hutcherson et al. (2008)"
        ),
        (
            "Reframing Solitude",
            "Reframe your current alone time from 'social rejection' to 'intentional sanctuary' by dedicating 15 minutes to an immersive creative or restorative solitary activity.",
            "Alters cognitive attribution from deficit-focused loneliness to autonomous solitude, boosting self-efficacy and restorative mood.",
            "Larson (1990) — The Solitary Side of Life; Long & Averill (2003)"
        ),
    ],
    "guilt": [
        (
            "Cognitive Restructuring",
            "Ask: Is this guilt proportionate? What would I say to a friend in this situation?",
            "Separates healthy remorse (which motivates repair) from toxic guilt (which only punishes).",
            "Standard CBT technique — Beck et al.; Burns, Feeling Good (1980)"
        ),
        (
            "Making Amends (Behavioural)",
            "If repair is possible, take one concrete step. If not, write a letter you don't send.",
            "Transforms passive guilt into active resolution, breaking the rumination cycle.",
            "Emotion-focused therapy (EFT) — Greenberg; 12-step amends process research"
        ),
        (
            "Self-Forgiveness Protocol",
            "Write down the event you regret, acknowledge the mistake objectively, articulate what you have learned since, and write: 'I hold accountability for my past, and I grant myself permission to grow beyond it.'",
            "Facilitates therapeutic emotional reconciliation, breaking the self-flagellation loop that impedes genuine behavioral change.",
            "Worthington & Scherer (2004) — Forgiveness and Reconciliation Clinical Model"
        ),
        (
            "Responsibility Pie Chart",
            "Draw a circle representing 100% of the situation you feel guilty about. Allocate realistic slices for other contributing factors (stress, lack of information, other people's actions, timing) before assigning your own slice.",
            "Corrects the cognitive distortion of personalization (assuming 100% blame for systemic or multi-variable outcomes).",
            "Greenberger & Padesky (1995) — Mind Over Mood CBT Workbook"
        ),
        (
            "Values-Aligned Repair Action",
            "Identify the core positive value that your guilt is trying to protect (e.g., honesty, loyalty, kindness). Perform one distinct action today that embodies that value.",
            "Channels moral distress into constructive moral agency, reinforcing positive self-concept.",
            "Tangney & Dearing (2002) — Shame and Guilt in Clinical Practice"
        ),
    ],
    "restlessness": [
        (
            "Mindful Body Scan",
            "Lie down. Slowly move attention from your toes to your head, noticing without judging.",
            "Channels restless mental energy into structured bodily awareness, inducing calm.",
            "MBSR — Kabat-Zinn (1990); extensively validated for restlessness and insomnia"
        ),
        (
            "Physical Discharge",
            "Do 20 jumping jacks, a brisk 5-minute walk, or shake your limbs vigorously.",
            "Restlessness often has unspent physical energy at its root; movement metabolises stress hormones.",
            "Somatic experiencing (Levine); exercise and cortisol reduction research"
        ),
        (
            "Autogenic Training",
            "Sit quietly with eyes closed. Repeat silently: 'My arms are heavy and warm... My breathing is calm and regular... My heartbeat is calm and steady' for 3 minutes.",
            "Uses self-induced verbal suggestions to stimulate the parasympathetic branch of the autonomic nervous system, quieting internal agitation.",
            "Schultz & Luthe (1959); Stetter & Kupper (2002) meta-analysis"
        ),
        (
            "Bilateral Stimulation Tapping",
            "Cross your arms over your chest and alternate gently tapping your left and right shoulders with your fingertips in a steady left-right rhythm for 1-2 minutes.",
            "Engages alternating bilateral hemisphere processing (the Butterfly Hug technique), reducing nervous physical tension and emotional agitation.",
            "Artigas & Jarero (1998); EMDR clinical stabilization protocols"
        ),
        (
            "Tactile Grounding with Temperature Contrast",
            "Hold an ice cube in your palm for 30 seconds, or run pleasantly warm water over your wrists, paying 100% attention to the precise sensory shift.",
            "Floods the somatosensory cortex with novel tactile input, interrupting the restless cognitive loop that fuels bodily fidgeting.",
            "Linehan (2014) — DBT distress tolerance sensory modalities"
        ),
    ],
    "hopelessness": [
        (
            "Values Clarification (ACT)",
            "Ask: If I felt 10% better, what is one thing I would do? What does that say about what I value?",
            "Reconnects to personal meaning when motivation has collapsed, without requiring mood to improve first.",
            "Acceptance and Commitment Therapy — Hayes, Wilson & Gifford"
        ),
        (
            "Behavioural Experiment",
            "Test the hopeless belief: 'Nothing will help.' Try one small thing and record the actual result.",
            "Hopelessness is a cognitive distortion — behavioural experiments provide evidence against it.",
            "CBT for depression — Beck's cognitive model of hopelessness"
        ),
        (
            "Micro-Goal Mastery Step",
            "Identify one task so ridiculously tiny it feels impossible to fail (e.g. drinking one glass of water, making your bed). Complete it and explicitly acknowledge: 'I did that.'",
            "Restores behavioral self-efficacy in depressed states where agency has shut down, initiating dopamine anticipation loops.",
            "Bandura (1977) — Self-Efficacy Mechanism in Human Agency"
        ),
        (
            "Cognitive Defusion from the 'Hopeless Narrative'",
            "Notice the thought 'Nothing will ever change' and mentally say it in an exaggerated slow-motion voice or humorous character voice.",
            "Destabilizes the literal verbal grip of depressive cognitions, allowing you to observe thoughts as ephemeral mental events rather than absolute reality.",
            "Hayes et al. (1999) — Acceptance and Commitment Therapy"
        ),
        (
            "Temporal Distancing (The 5-Year View)",
            "Close your eyes and visualize yourself 5 years into the future looking back at this exact day as a difficult, transient chapter that you survived.",
            "Shifts perspective from myopic present-moment despair to longitudinal resilience, dampening affective distress in the amygdala.",
            "Bruehlman-Senecal & Ayduk (2015) — Journal of Personality and Social Psychology"
        ),
    ],
    "gratitude": [
        (
            "Gratitude Journaling",
            "Write down three specific things that went well today and why.",
            "Repeatedly shown to increase sustained positive affect by shifting attentional bias toward the positive.",
            "Emmons & McCullough (2003) — 'Counting Blessings' study"
        ),
        (
            "Savoring Practice",
            "Pause on a positive moment and deliberately extend it — notice details, replay it mentally.",
            "Amplifies and prolongs positive emotion by countering hedonic adaptation.",
            "Bryant & Veroff — Savoring: A New Model of Positive Experience (2007)"
        ),
        (
            "Mental Subtraction of Positive Events",
            "Think of an important blessing in your life (a loved one, an achievement, a home). Imagine what life would be like if that event had never happened, then return to the present.",
            "Overcomes hedonic adaptation far more effectively than simple counting of blessings, renewing emotional appreciation for existing circumstances.",
            "Koo, Algoe, Wilson, & Gilbert (2008) — Journal of Personality and Social Psychology"
        ),
        (
            "Gratitude Expression Letter",
            "Spend 5 minutes drafting a brief, genuine message to someone who helped or influenced you, detailing specifically what they did and how it affected you.",
            "Strengthens interpersonal prosocial bonds and creates sustained boosts in subjective well-being lasting up to a month.",
            "Seligman, Steen, Park, & Peterson (2005) — Positive Psychology Progress"
        ),
        (
            "Sensory Appreciation Walk",
            "Take a 5-minute walk focusing exclusively on finding 3 aesthetic details: light filtering through a tree, an intricate pattern, or a pleasant ambient sound.",
            "Expands attentional breadth and elicits mild awe, which lowers pro-inflammatory cytokines and reinforces emotional well-being.",
            "Stellar et al. (2015) — Emotion journal on Awe, Positive Emotions and Cytokines"
        ),
    ],
    "calm": [
        (
            "Box Breathing",
            "Inhale for 4 counts, hold for 4, exhale for 4, hold for 4. Repeat.",
            "Regulates the autonomic nervous system and lowers physiological arousal.",
            "Standard clinical stress-reduction protocol; supported by HRV biofeedback research"
        ),
        (
            "Single-Point Focus Meditation",
            "Sit quietly and rest your attention on one neutral point — your breath, a sound, a flame.",
            "Trains sustained attention and reduces the mind-wandering associated with low-grade stress.",
            "Core technique in Mindfulness-Based Stress Reduction — Kabat-Zinn (1990)"
        ),
        (
            "Non-Sleep Deep Rest (NSDR)",
            "Lie flat on your back, relax your jaw, and spend 10 minutes performing a slow progressive sensory sweep from head to toe, allowing deep physical relaxation while retaining alert awareness.",
            "Accelerates dopamine replenishment in the striatum and reduces sympathetic output, promoting neural recovery without sleep.",
            "Kjaer et al. (2002); Huberman (2021) — Stanford Neurobiology"
        ),
        (
            "Anchored Sensory Presence",
            "Rest both palms on your thighs or the table. Pay laser-focused attention to the weight, warmth, and texture beneath your skin for 60 seconds.",
            "Diverts neural activity away from the default mode network (mind-wandering and rumination) to the somatosensory task-positive network.",
            "Farb et al. (2007) — Attending to the present: mindfulness meditation reveals distinct neural modes"
        ),
        (
            "Slow-Paced Respiration (0.1 Hz Resonance)",
            "Breathe in for 5 seconds through your nose, breathe out for 5 seconds through your nose (6 breaths per minute). Continue for 3 minutes.",
            "Synchronizes heart rate oscillations with vascular tone (heart rate variability resonance), optimizing baroreceptor sensitivity and calm.",
            "Lehrer & Gevirtz (2014) — Heart rate variability biofeedback: how and why does it work?"
        ),
    ],
    "contentment": [
        (
            "Values-Based Reflection",
            "Ask: what do I already have that aligns with what truly matters to me?",
            "Shifts focus from acquisition to appreciation, reducing hedonic-treadmill effects.",
            "Acceptance and Commitment Therapy — Hayes et al."
        ),
        (
            "Comparison Detox",
            "Notice one moment today you compared yourself to someone else, and redirect attention to your own circumstances.",
            "Social comparison is a primary driver of dissatisfaction; redirecting attention restores baseline contentment.",
            "Festinger's Social Comparison Theory; positive psychology applications"
        ),
        (
            "Sufficient Mindset Practice",
            "Look around your immediate surroundings and silently affirm: 'Right now, in this exact room and this exact minute, I have enough breath, safety, and shelter to be okay.'",
            "Switches off evolutionarily conserved threat-and-scarcity monitoring circuits in the brain, inducing physiological contentment.",
            "Gilbert (2014) — The Compassionate Mind Approach; evolutionary affective neuroscience"
        ),
        (
            "Downward Social Comparison",
            "Reflect gently on difficulties or systemic hardships that others (or your own past self) have endured that you are currently spared from.",
            "Enhances subjective life satisfaction and reduces relative deprivation by recalibrating hedonic expectations.",
            "Wills (1981) — Downward comparison theory in social psychology"
        ),
        (
            "Post-Achievement Pause",
            "When you finish even a minor task, deliberately refrain from rushing immediately into the next task. Pause for 30 seconds to acknowledge its completion.",
            "Counters hedonic treadmill dopamine spikes by consolidating the reward circuit's satisfaction phase (savoring completion).",
            "Knutson et al. (2001); Schultz (2016) — Dopamine reward prediction error research"
        ),
    ],
    "hope": [
        (
            "Hope Mapping",
            "Write down one goal, one pathway to reach it, and one reason you believe you can.",
            "Builds agency and pathways thinking, the two components shown to predict resilience and wellbeing.",
            "C.R. Snyder — Hope Theory (1991+)"
        ),
        (
            "Best Possible Self Exercise",
            "Spend 10 minutes writing about your life going as well as it possibly could in the future.",
            "One of the most replicated positive-psychology interventions for boosting optimism and positive affect.",
            "King (2001); Sheldon & Lyubomirsky (2006)"
        ),
        (
            "Agency Self-Talk Cue",
            "Recall one major difficulty you successfully navigated in the past. State clearly: 'I have faced uncertainty before, I adapted, and I can take the next step now.'",
            "Reactivates stored episodic memory of mastery and agency, directly counteracting state helplessness.",
            "Bandura (1997) — Self-Efficacy: The Exercise of Control; Snyder's Agency component"
        ),
        (
            "Pathways Brainstorming",
            "Write down one goal you care about, then rapidly list 3 completely different alternative routes to progress toward it if your primary route gets blocked.",
            "Strengthens cognitive flexibility and Snyder's 'pathways thinking', the core predictor of resilience under adversity.",
            "Snyder et al. (1996) — Development and validation of the State Hope Scale"
        ),
        (
            "Benefit Finding Reflection",
            "Identify one past obstacle that eventually led to an unexpected strength, insight, or connection in your life.",
            "Conditions positive cognitive reappraisal and optimism, training the brain to anticipate future growth despite current difficulties.",
            "Affleck & Tennen (1996) — Construing benefits from adversity; Journal of Consulting and Clinical Psychology"
        ),
    ],
}

MENU_EMOTIONS = [
    "anxiety",
    "grief",
    "panic",
    "overwhelmed",
    "loneliness",
    "guilt",
    "restlessness",
    "hopelessness",
    "gratitude",
    "calm",
    "contentment",
    "hope",
]

# ─────────────────────────────────────────────
# SECTION 3: ADK AGENT FOR COMMENTARY
# ─────────────────────────────────────────────

DHIKR_COMMENTARY_PROMPT = """
You are Sakina, a compassionate Islamic wellness guide.
You will be given a user's emotional state and a set of dhikr practices.
Your job is to write a brief, warm, deeply personal introduction (4-6 sentences) that:
1. Validates the user's emotional state with empathy
2. Explains WHY these specific practices are suited to what they are feeling
3. Connects the Islamic wisdom to a modern psychological insight naturally
4. Ends with one sentence of gentle encouragement to begin

Do NOT list the practices again. Do NOT use bullet points. Write as if speaking warmly to a friend.
Keep it concise and human — this is a guide, not a lecture.
"""

SECULAR_COMMENTARY_PROMPT = """
You are Sakina, a compassionate evidence-based wellness guide.
You will be given a user's emotional state and a set of scientifically-supported practices.
Your job is to write a brief, warm, personal introduction (4-6 sentences) that:
1. Validates the user's emotional state with empathy and without judgment
2. Explains the psychological reasoning behind why these practices help
3. Normalises what they are feeling using psychological language (not religious)
4. Ends with one sentence of gentle encouragement to begin

Do NOT list the practices again. Do NOT use bullet points. Write as if speaking warmly to a friend.
Keep it concise and human — this is a guide, not a lecture.
"""

CLINICAL_SCIENTIFIC_COMMENTARY_PROMPT = SECULAR_COMMENTARY_PROMPT
CLINICAL_SCIENTIFIC_TABLE = SECULAR_TABLE


PRACTICE_PERSONALIZATION_PROMPT = """
You are Sakina, a compassionate {framework} wellness guide.

The user is feeling: {emotional_state}.{free_text_clause}

Below is a numbered list of practices that have already been selected for them.
Each practice's wording is fixed and must NOT be rewritten, translated, or quoted back at length.

{listed_practices}

For EACH practice above, in the same order, write one short personalized note (2-4 sentences) that:
1. Explains specifically why THIS practice suits what the user is feeling right now (not a generic reason)
2. Where it would genuinely help, suggests one small tailored variation they could try — for example an
   adjusted repetition count, a slower pace, pairing it with a breath count, or a moment of day that fits
   their situation. Only suggest a variation if it adds real value; otherwise skip that part.

Rules:
- Do not restate or quote the practice's own translation/instruction text verbatim.
- Do not add your own numbering, headers, or bullet points inside a note.
- Separate the notes with the exact delimiter "###" on its own line, and output NOTHING else
  (no preamble, no closing remarks) — just the {count} notes separated by {count_minus_one} delimiters.
"""


async def get_practice_personalizations(
    emotional_state: str,
    free_text: str,
    entries: list,
    mode: str,
    runner: Runner,
    session_id: str,
    user_id: str = USER_ID,
) -> list:
    """
    Asks the agent to produce one personalized note per practice, explaining why
    that specific practice fits the user's situation and optionally suggesting a
    tailored variation. The static practice content itself (Arabic/translation/
    citation, or instruction/why/source) is never altered by this step.

    Returns a list of strings, same length and order as `entries`. Falls back to
    a generic, locally-generated note per entry if the agent call fails or the
    response can't be cleanly split.
    """
    is_islamic = mode not in ("secular", "clinical_scientific")
    framework = "Islamic" if is_islamic else "evidence-based, clinical & scientific"

    if is_islamic:
        listed_practices = "\n".join(
            f'{i}. "{e[2]}" — {e[3]}'
            for i, e in enumerate(entries, 1)
        )
    else:
        listed_practices = "\n".join(
            f"{i}. {e[0]}: {e[1]}"
            for i, e in enumerate(entries, 1)
        )

    free_text_clause = f' They described it in their own words as: "{free_text}".' if free_text else ""

    prompt = PRACTICE_PERSONALIZATION_PROMPT.format(
        framework=framework,
        emotional_state=emotional_state,
        free_text_clause=free_text_clause,
        listed_practices=listed_practices,
        count=len(entries),
        count_minus_one=max(len(entries) - 1, 0),
    )

    fallback = [
        "This was chosen because it directly matches what you're feeling right now — let it meet you where you are."
        for _ in entries
    ]

    try:
        response = runner.run_async(
            user_id=user_id or USER_ID,
            session_id=session_id,
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=prompt)]
            )
        )

        raw = ""
        async for event in response:
            if event.is_final_response() and event.content and event.content.parts:
                raw = event.content.parts[0].text

        notes = [n.strip() for n in raw.split("###") if n.strip()]

        if len(notes) == len(entries):
            return notes

        return fallback

    except Exception:
        return fallback


async def get_ai_commentary(
    emotional_state: str,
    mode: str,
    runner: Runner,
    session_id: str,
    user_id: str = USER_ID,
) -> str:
    """Gets personalised AI commentary for the given emotional state and mode."""
    is_islamic = mode not in ("secular", "clinical_scientific")
    system_prompt = DHIKR_COMMENTARY_PROMPT if is_islamic else CLINICAL_SCIENTIFIC_COMMENTARY_PROMPT
    practice_type = "dhikr and du'a practices" if is_islamic else "clinical & scientific practices"

    user_prompt = (
        f"The user is feeling: {emotional_state}.\n"
        f"You are about to present them with {practice_type} tailored to this state.\n"
        f"Write your warm, personal introduction now."
    )

    try:
        response = runner.run_async(
            user_id=user_id or USER_ID,
            session_id=session_id,
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=user_prompt)]
            )
        )

        commentary = ""
        async for event in response:
            if event.is_final_response() and event.content and event.content.parts:
                commentary = event.content.parts[0].text

        return commentary

    except Exception as e:
        return f"[Commentary unavailable: {e}]"


# ─────────────────────────────────────────────
# SECTION 4: DISPLAY FUNCTIONS
# ─────────────────────────────────────────────

def display_dhikr(entries: list) -> None:
    """Prints dhikr entries in a clean, readable terminal format."""
    for i, (arabic, transliteration, translation, reference, repetitions) in enumerate(entries, 1):
        print(f"\n  {'─' * 44}")
        print(f"  Practice {i}")
        print(f"  {'─' * 44}")
        print(f"\n  ❝ {arabic} ❞")
        print(f"\n  {transliteration}")
        print(f"  \"{translation}\"")
        print(f"\n  📖 {reference}")
        print(f"  🔁 {repetitions}")


def display_clinical_scientific(entries: list) -> None:
    """Prints clinical & scientific practice entries in a clean, readable terminal format."""
    for i, (name, instruction, why, source) in enumerate(entries, 1):
        print(f"\n  {'─' * 44}")
        print(f"  Practice {i}: {name}")
        print(f"  {'─' * 44}")
        print(f"\n  How: {instruction}")
        print(f"\n  Why it works: {why}")
        print(f"\n  📚 Source: {source}")

# Backwards-compatible alias
display_secular = display_clinical_scientific


# ─────────────────────────────────────────────
# SECTION 5: EMOTION RESOLUTION
# ─────────────────────────────────────────────

async def resolve_emotion_with_ai(
    free_text: str,
    runner: Runner,
    session_id: str,
    user_id: str = USER_ID,
) -> str:
    """
    Uses Gemini to map a free-text emotional description to one of the
    canonical emotion keys in our table.
    """
    valid_keys = ", ".join(MENU_EMOTIONS)
    prompt = (
        f'A user described their emotional state as: "{free_text}".\n'
        f"Map this to exactly one of these emotion labels: {valid_keys}.\n"
        f"Reply with only the single matching word, nothing else."
    )

    try:
        response = runner.run_async(
            user_id=user_id or USER_ID,
            session_id=session_id,
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=prompt)]
            )
        )

        result = ""
        async for event in response:
            if event.is_final_response() and event.content and event.content.parts:
                result = event.content.parts[0].text.strip().lower()

        # Validate the returned key is one we know
        if result in MENU_EMOTIONS:
            return result

    except Exception:
        pass

    # Fallback: simple keyword match
    for emotion in MENU_EMOTIONS:
        if emotion in free_text.lower():
            return emotion

    return "anxiety"  # safe default


# ─────────────────────────────────────────────
# SECTION 6: MAIN DHIKR FLOW
# ─────────────────────────────────────────────

async def main():
    print("\n" + "=" * 50)
    print("     Sakina — Dhikr & Practice Guide 🌿")
    print("=" * 50)

    # ── Mode selection ──
    print("\nHow would you like your suggestions today?")
    print("  1. Islamic (Dhikr & Du'a)")
    print("  2. Clinical & Scientific (Evidence-based practices only)")
    print()

    while True:
        mode_input = input("Enter 1 or 2: ").strip()
        if mode_input == "1":
            mode = "islamic"
            table = DHIKR_TABLE
            break
        elif mode_input == "2":
            mode = "clinical_scientific"
            table = CLINICAL_SCIENTIFIC_TABLE
            break
        else:
            print("Please enter 1 or 2.")

    # ── ADK setup ──
    session_id = "dhikr_session"
    system_prompt = DHIKR_COMMENTARY_PROMPT if mode == "islamic" else SECULAR_COMMENTARY_PROMPT

    commentary_agent = Agent(
        name="SakinaDhikrGuide",
        model=get_auxiliary_model(),
        instruction=system_prompt,
    )

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id
    )

    # Separate session for emotion resolution
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id="emotion_resolver"
    )

    runner = Runner(
        agent=commentary_agent,
        app_name=APP_NAME,
        session_service=session_service
    )

    # ── Emotion selection ──
    print("\nHow are you feeling right now?")
    print()
    for i, emotion in enumerate(MENU_EMOTIONS, 1):
        print(f"  {i}. {emotion.capitalize()}")
    print(f"  {len(MENU_EMOTIONS) + 1}. Describe in your own words")
    print()

    while True:
        choice = input("Enter a number or type your feeling: ").strip()

        # Numeric menu choice
        if choice.isdigit():
            num = int(choice)
            if 1 <= num <= len(MENU_EMOTIONS):
                emotional_state = MENU_EMOTIONS[num - 1]
                break
            elif num == len(MENU_EMOTIONS) + 1:
                free_text = input("\nDescribe how you're feeling: ").strip()
                if free_text:
                    print("\n  Reflecting on what you've shared...")
                    emotional_state = await resolve_emotion_with_ai(
                        free_text, runner, "emotion_resolver"
                    )
                    print(f"  I hear you — this sounds closest to: {emotional_state}\n")
                    break
            else:
                print(f"  Please enter a number between 1 and {len(MENU_EMOTIONS) + 1}.")

        # Free text fallback (non-numeric input)
        elif len(choice) > 2:
            print("\n  Reflecting on what you've shared...")
            emotional_state = await resolve_emotion_with_ai(choice, runner, "emotion_resolver")
            print(f"  I hear you — this sounds closest to: {emotional_state}\n")
            break
        else:
            print(f"  Please enter a number or describe your feeling.")

    # ── Fetch practices ──
    entries = table.get(emotional_state, table.get("anxiety"))

    # ── AI commentary ──
    print("\n" + "=" * 50)
    print(f"  For what you're feeling: {emotional_state.capitalize()}")
    print("=" * 50)
    print("\n  One moment...\n")

    commentary = await get_ai_commentary(emotional_state, mode, runner, session_id)
    print(f"  {commentary}\n")

    # ── Display practices ──
    if mode == "islamic":
        display_dhikr(entries)
    else:
        display_clinical_scientific(entries)

    print(f"\n  {'─' * 44}")
    print("  May this bring you stillness. 🌿")
    print(f"  {'─' * 44}\n")


if __name__ == "__main__":
    asyncio.run(main())