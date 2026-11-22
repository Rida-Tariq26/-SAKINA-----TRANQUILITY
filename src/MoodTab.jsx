import { useState, useEffect } from "react";
import { useAuth } from "./AuthContext";
import { apiFetch } from "./apiKeyHelper";

// ─────────────────────────────────────────────
// MOOD TAB
// Standalone Sakina module — logs emotional
// states over time and surfaces AI-synthesized
// trend commentary from the /api/mood backend.
// ─────────────────────────────────────────────

const MOOD_EMOTIONS = [
    "anxiety", "grief", "panic", "overwhelmed", "loneliness",
    "guilt", "restlessness", "hopelessness", "calm", "gratitude",
    "contentment", "hope",
];

const SIGNAL_COPY = {
    improving: { label: "Trending lighter", icon: "↗" },
    escalating: { label: "Trending heavier", icon: "↘" },
    stable: { label: "Holding steady", icon: "→" },
};

const MoodTrendChart = ({ entries, t }) => {
    if (!entries || entries.length < 2) return null;
    const data = entries.slice(-14);
    const width = 320;
    const height = 66;
    const padding = 12;

    const points = data.map((entry, index) => {
        const x = padding + (index / (data.length - 1)) * (width - 2 * padding);
        const y = height - padding - ((entry.intensity - 1) / 9) * (height - 2 * padding);
        return { x, y, ...entry };
    });

    const pathD = points.reduce((acc, pt, i) => `${acc} ${i === 0 ? "M" : "L"} ${pt.x} ${pt.y}`, "");
    const areaD = `${pathD} L ${points[points.length - 1].x} ${height - padding} L ${points[0].x} ${height - padding} Z`;

    return (
        <div style={{ marginTop: "0.7rem", width: "100%" }}>
            <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "66px", overflow: "visible" }}>
                <defs>
                    <linearGradient id="moodTrendGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor={t.glow} stopOpacity="0.28" />
                        <stop offset="100%" stopColor={t.glow} stopOpacity="0.0" />
                    </linearGradient>
                </defs>
                <path d={areaD} fill="url(#moodTrendGrad)" />
                <path d={pathD} fill="none" stroke={t.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                {points.map((pt, i) => (
                    <circle key={i} cx={pt.x} cy={pt.y} r="3.5" fill={t.bgBase} stroke={t.gold} strokeWidth="1.5" />
                ))}
            </svg>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.68rem", color: t.textMuted, marginTop: "4px" }}>
                <span>{data[0]?.timestamp?.slice(5, 10)}</span>
                <span>Intensity Flow ({data.length} check-ins)</span>
                <span>{data[data.length - 1]?.timestamp?.slice(5, 10)}</span>
            </div>
        </div>
    );
};

const MoodTab = ({ isDark, tokensRef }) => {
    const { user } = useAuth();
    const t = tokensRef ? (isDark ? tokensRef.dark : tokensRef.light) : (isDark
        ? {
            bgBase: "#07111C", glass: "rgba(13,27,42,0.55)", glassCard: "rgba(18,35,52,0.70)",
            border: "rgba(196,132,90,0.18)", borderGlow: "rgba(196,132,90,0.45)",
            innerLight: "rgba(255,255,255,0.05)", glow: "#C4845A", gold: "#E8B97A",
            goldSoft: "#D4A06A", textPrimary: "#F0E6D3", textSecond: "#9DB4C0",
            textMuted: "#4A6878", shadow: "0 8px 32px rgba(0,0,0,0.45), 0 2px 8px rgba(0,0,0,0.3)",
            shadowGlow: "0 0 40px rgba(196,132,90,0.12), 0 8px 32px rgba(0,0,0,0.45)",
        }
        : {
            bgBase: "#E8DCCB", glass: "rgba(255,253,248,0.62)", glassCard: "rgba(255,253,248,0.82)",
            border: "rgba(160,98,60,0.18)", borderGlow: "rgba(160,98,60,0.42)",
            innerLight: "rgba(255,255,255,0.55)", glow: "#A0622A", gold: "#8A4E1A",
            goldSoft: "#B07040", textPrimary: "#1C2E40", textSecond: "#4A6272",
            textMuted: "#8A9FAA", shadow: "0 8px 32px rgba(100,70,40,0.18), 0 2px 8px rgba(100,70,40,0.10)",
            shadowGlow: "0 0 40px rgba(160,98,60,0.10), 0 8px 32px rgba(100,70,40,0.18)",
        });

    const [mode, setMode] = useState("islamic");
    const [emotion, setEmotion] = useState("");
    const [intensity, setIntensity] = useState(5);
    const [note, setNote] = useState("");
    const [submitting, setSubmitting] = useState(false);
    const [dashboard, setDashboard] = useState(null);
    const [dashboardLoading, setDashboardLoading] = useState(false);
    const [justLogged, setJustLogged] = useState(false);

    // Deletion states
    const [deleteConfirmId, setDeleteConfirmId] = useState(null);
    const [deletingId, setDeletingId] = useState(null);
    const [deleteError, setDeleteError] = useState("");
    const [actionMessage, setActionMessage] = useState("");

    const labelStyle = {
        fontSize: "0.68rem",
        letterSpacing: "0.14em",
        textTransform: "uppercase",
        color: t.textMuted,
        marginBottom: "1rem",
        display: "block",
    };

    const fetchDashboard = (currentMode = mode, showSpinner = false) => {
        if (showSpinner) setDashboardLoading(true);
        return apiFetch(`/api/mood?mode=${currentMode}`)
            .then((res) => res.json())
            .then((data) => {
                setDashboard(data);
                return data;
            })
            .catch(() => {
                if (!dashboard) {
                    setDashboard({
                        trends: { has_data: false },
                        commentary: "Once you start logging how you feel, patterns and reflections will appear here.",
                        recent_entries: [],
                    });
                }
            })
            .finally(() => {
                if (showSpinner) setDashboardLoading(false);
            });
    };

    useEffect(() => {
        let isMounted = true;
        if (!dashboard) {
            setDashboardLoading(true);
        }
        apiFetch(`/api/mood?mode=${mode}`)
            .then((res) => res.json())
            .then((data) => {
                if (isMounted) setDashboard(data);
            })
            .catch(() => {
                if (isMounted && !dashboard) {
                    setDashboard({
                        trends: { has_data: false },
                        commentary: "Once you start logging how you feel, patterns and reflections will appear here.",
                        recent_entries: [],
                    });
                }
            })
            .finally(() => {
                if (isMounted) setDashboardLoading(false);
            });
        return () => {
            isMounted = false;
        };
    }, [mode, user?.sub]);

    const submitMood = async () => {
        if (!emotion || submitting) return;
        setSubmitting(true);
        try {
            const res = await apiFetch("/api/mood", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ emotion, intensity, note, mode }),
            });
            const data = await res.json();
            setDashboard(data);
            setJustLogged(true);
            setEmotion("");
            setNote("");
            setIntensity(5);
            setTimeout(() => setJustLogged(false), 2400);
        } catch {
            // Keep existing dashboard if submit had network blip
        } finally {
            setSubmitting(false);
        }
    };

    const handleDeleteEntry = async (entryId) => {
        if (!entryId || deletingId) return;
        setDeletingId(entryId);
        setDeleteError("");
        try {
            const res = await apiFetch(`/api/mood/${entryId}`, {
                method: "DELETE",
            });
            if (!res.ok) {
                throw new Error(`Deletion failed with status ${res.status}`);
            }
            setDeleteConfirmId(null);
            setActionMessage("Check-in removed.");
            setTimeout(() => setActionMessage(""), 2400);

            // Fetch fresh dashboard data to immediately update trend calculations, recent entries, and AI reflection
            await fetchDashboard(mode, false);
        } catch (err) {
            setDeleteError("Could not remove check-in. Please try again.");
            setTimeout(() => setDeleteError(""), 3500);
        } finally {
            setDeletingId(null);
        }
    };

    const trends = dashboard?.trends;
    const signal = trends?.overall_signal ? SIGNAL_COPY[trends.overall_signal] : null;

    return (
        <div style={{ padding: "clamp(1rem, 3vw, 2.2rem) clamp(0.9rem, 3vw, 2rem) 2.6rem", overflowY: "auto", height: "100%", animation: "fadeUp 0.5s ease forwards" }}>

            {/* Notification messages */}
            {actionMessage && (
                <div style={{
                    background: `${t.glow}18`,
                    border: `1px solid ${t.borderGlow}`,
                    borderRadius: "10px",
                    padding: "9px 16px",
                    marginBottom: "1.2rem",
                    fontSize: "0.8rem",
                    color: t.gold,
                    animation: "fadeIn 0.25s ease",
                }}>
                    {actionMessage}
                </div>
            )}
            {deleteError && (
                <div style={{
                    background: "rgba(196, 132, 90, 0.12)",
                    border: `1px solid ${t.borderGlow}`,
                    borderRadius: "10px",
                    padding: "9px 16px",
                    marginBottom: "1.2rem",
                    fontSize: "0.8rem",
                    color: t.textPrimary,
                    animation: "fadeIn 0.25s ease",
                }}>
                    {deleteError}
                </div>
            )}

            {/* Mode switch */}
            <div style={{ display: "flex", gap: "0.6rem", marginBottom: "1.8rem", flexWrap: "wrap" }}>
                {[
                    { key: "islamic", label: "Islamic" },
                    { key: "clinical_scientific", label: "Clinical & Scientific" },
                ].map(opt => (
                    <button
                        key={opt.key}
                        onClick={() => {
                            if (mode !== opt.key) {
                                setMode(opt.key);
                                setDashboard(null);
                            }
                        }}
                        style={{
                            background: (mode === opt.key || (opt.key === "clinical_scientific" && mode === "secular")) ? `${t.glow}18` : t.glass,
                            border: `1px solid ${(mode === opt.key || (opt.key === "clinical_scientific" && mode === "secular")) ? t.borderGlow : t.border}`,
                            borderRadius: "20px",
                            padding: "7px 18px",
                            cursor: "pointer",
                            color: (mode === opt.key || (opt.key === "clinical_scientific" && mode === "secular")) ? t.glow : t.textMuted,
                            fontSize: "0.76rem",
                            letterSpacing: "0.06em",
                            transition: "all 0.22s ease",
                            backdropFilter: "blur(12px)",
                            WebkitBackdropFilter: "blur(12px)",
                        }}
                    >
                        {opt.label}
                    </button>
                ))}
            </div>

            {/* ── Log entry card ── */}
            <div className="glass-card" style={{ borderRadius: "14px", padding: "clamp(1.1rem, 3vw, 1.8rem)", marginBottom: "2rem" }}>
                <span style={labelStyle}>How are you feeling right now?</span>

                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.55rem", marginBottom: "1.6rem" }}>
                    {MOOD_EMOTIONS.map(em => (
                        <button
                            key={em}
                            onClick={() => setEmotion(em)}
                            style={{
                                background: emotion === em ? `${t.glow}18` : t.glass,
                                border: `1px solid ${emotion === em ? t.borderGlow : t.border}`,
                                borderRadius: "20px",
                                padding: "8px 17px",
                                cursor: "pointer",
                                color: emotion === em ? t.glow : t.textSecond,
                                fontSize: "0.8rem",
                                transition: "all 0.2s ease",
                                textTransform: "capitalize",
                            }}
                        >
                            {em}
                        </button>
                    ))}
                </div>

                <span style={{ ...labelStyle, marginBottom: "0.6rem" }}>
                    Intensity — {intensity}/10
                </span>
                <input
                    type="range"
                    min={1}
                    max={10}
                    value={intensity}
                    onChange={e => setIntensity(Number(e.target.value))}
                    style={{
                        width: "100%",
                        marginBottom: "1.5rem",
                        accentColor: t.glow,
                        height: "4px",
                    }}
                />

                <span style={{ ...labelStyle, marginBottom: "0.6rem" }}>Anything you'd like to note? (optional)</span>
                <textarea
                    value={note}
                    onChange={e => setNote(e.target.value)}
                    placeholder="A few words about what's going on…"
                    rows={2}
                    style={{
                        width: "100%",
                        background: t.glassCard,
                        backdropFilter: "blur(16px)",
                        WebkitBackdropFilter: "blur(16px)",
                        border: `1px solid ${t.border}`,
                        borderRadius: "10px",
                        padding: "11px 15px",
                        color: t.textPrimary,
                        fontSize: "0.85rem",
                        fontFamily: "'Inter', sans-serif",
                        outline: "none",
                        resize: "none",
                        fontWeight: 300,
                        marginBottom: "1.4rem",
                    }}
                />

                <button
                    onClick={submitMood}
                    disabled={!emotion || submitting}
                    style={{
                        background: emotion && !submitting
                            ? `linear-gradient(135deg, ${t.glow}, ${t.goldSoft})`
                            : t.border,
                        border: "none",
                        borderRadius: "10px",
                        padding: "11px 26px",
                        cursor: emotion && !submitting ? "pointer" : "default",
                        color: emotion && !submitting ? (isDark ? t.bgBase : "#fff") : t.textMuted,
                        fontSize: "0.82rem",
                        letterSpacing: "0.04em",
                        boxShadow: emotion && !submitting ? `0 4px 16px rgba(196,132,90,0.3)` : "none",
                        transition: "all 0.22s ease",
                    }}
                >
                    {submitting ? "Logging…" : justLogged ? "✓ Logged" : "Log this feeling"}
                </button>
            </div>

            {/* ── Dashboard ── */}
            {dashboardLoading ? (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", padding: "2.5rem 0", gap: "1rem" }}>
                    <div style={{
                        width: "30px", height: "30px", borderRadius: "50%",
                        border: `2px solid ${t.border}`,
                        borderTopColor: t.glow,
                        animation: "spinSlow 1s linear infinite",
                    }} />
                    <span style={{ fontSize: "0.78rem", color: t.textMuted, letterSpacing: "0.08em" }}>Reflecting on your patterns…</span>
                </div>
            ) : dashboard?.error ? (
                <div style={{ color: t.textMuted, fontSize: "0.88rem" }}>Something went wrong loading your history. Please try again.</div>
            ) : trends && !trends.has_data ? (
                <div className="glass-card" style={{ borderRadius: "14px", padding: "1.8rem", textAlign: "center" }}>
                    <p style={{ fontSize: "0.88rem", color: t.textSecond, lineHeight: 1.8, fontWeight: 300 }}>
                        {dashboard.commentary || "Once you start logging how you feel, I'll begin noticing patterns and reflecting them back to you here."}
                    </p>
                </div>
            ) : (
                <>
                    {/* Signal summary row & Intensity Flow Chart */}
                    {trends && !trends.insufficient_for_trend && (
                        <div style={{ marginBottom: "1.6rem" }}>
                            <div style={{ display: "flex", gap: "0.8rem", marginBottom: "0.8rem", flexWrap: "wrap" }}>
                                {signal && (
                                    <div className="glass-card" style={{
                                        borderRadius: "12px", padding: "1rem 1.2rem", flex: "1 1 130px", minWidth: 0,
                                        display: "flex", alignItems: "center", gap: "10px",
                                    }}>
                                        <span style={{ fontSize: "1.1rem", color: t.gold }}>{signal.icon}</span>
                                        <div>
                                            <div style={{ fontSize: "0.85rem", color: t.textPrimary, fontWeight: 500 }}>{signal.label}</div>
                                            <div style={{ fontSize: "0.7rem", color: t.textMuted }}>last {trends.window_days} days</div>
                                        </div>
                                    </div>
                                )}
                                <div className="glass-card" style={{
                                    borderRadius: "12px", padding: "1rem 1.2rem", flex: "1 1 130px", minWidth: 0,
                                }}>
                                    <div style={{ fontSize: "0.85rem", color: t.textPrimary, fontWeight: 500, textTransform: "capitalize" }}>
                                        {trends.dominant_state}
                                    </div>
                                    <div style={{ fontSize: "0.7rem", color: t.textMuted }}>most frequent state</div>
                                </div>
                                {trends.logging_streak_days > 0 && (
                                    <div className="glass-card" style={{
                                        borderRadius: "12px", padding: "1rem 1.2rem", flex: "1 1 130px", minWidth: 0,
                                    }}>
                                        <div style={{ fontSize: "0.85rem", color: t.textPrimary, fontWeight: 500 }}>
                                            {trends.logging_streak_days} day{trends.logging_streak_days === 1 ? "" : "s"}
                                        </div>
                                        <div style={{ fontSize: "0.7rem", color: t.textMuted }}>logging streak</div>
                                    </div>
                                )}
                            </div>

                            {dashboard?.recent_entries?.length >= 2 && (
                                <div className="glass-card" style={{ borderRadius: "12px", padding: "1rem 1.25rem" }}>
                                    <span style={{ fontSize: "0.68rem", letterSpacing: "0.1em", textTransform: "uppercase", color: t.textMuted, display: "block" }}>
                                        Intensity Trajectory
                                    </span>
                                    <MoodTrendChart entries={dashboard.recent_entries} t={t} />
                                </div>
                            )}
                        </div>
                    )}

                    {/* AI commentary */}
                    <div className="glass-card" style={{ borderRadius: "14px", padding: "clamp(1.1rem, 3vw, 1.8rem)", marginBottom: "1.6rem" }}>
                        <span style={labelStyle}>Reflection</span>
                        <p style={{ fontSize: "0.9rem", lineHeight: 1.85, color: t.textSecond, fontWeight: 300 }}>
                            {dashboard?.commentary}
                        </p>
                    </div>

                    {/* Recent entries */}
                    {dashboard?.recent_entries?.length > 0 && (
                        <div>
                            <span style={labelStyle}>Recent check-ins</span>
                            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                                {[...dashboard.recent_entries].reverse().map((entry, i) => {
                                    const entryId = entry.id;
                                    const isConfirming = deleteConfirmId === entryId;
                                    const isDeleting = deletingId === entryId;

                                    return (
                                        <div key={entryId || i} style={{
                                            display: "flex",
                                            alignItems: "center",
                                            justifyContent: "space-between",
                                            flexWrap: "wrap",
                                            gap: "8px",
                                            background: t.glass,
                                            backdropFilter: "blur(12px)",
                                            WebkitBackdropFilter: "blur(12px)",
                                            border: `1px solid ${isConfirming ? t.borderGlow : t.border}`,
                                            borderRadius: "10px",
                                            padding: "10px 14px",
                                            transition: "border-color 0.2s ease",
                                        }}>
                                            {isConfirming ? (
                                                <div style={{
                                                    display: "flex",
                                                    alignItems: "center",
                                                    justifyContent: "space-between",
                                                    width: "100%",
                                                    gap: "8px",
                                                    flexWrap: "wrap",
                                                }}>
                                                    <span style={{ fontSize: "0.78rem", color: t.textPrimary }}>
                                                        Delete check-in for <strong style={{ textTransform: "capitalize" }}>{entry.state}</strong>?
                                                    </span>
                                                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                                                        <button
                                                            onClick={() => handleDeleteEntry(entryId)}
                                                            disabled={isDeleting}
                                                            style={{
                                                                background: `${t.glow}20`,
                                                                border: `1px solid ${t.borderGlow}`,
                                                                borderRadius: "7px",
                                                                padding: "4px 12px",
                                                                fontSize: "0.74rem",
                                                                color: t.gold,
                                                                cursor: isDeleting ? "default" : "pointer",
                                                                fontWeight: 500,
                                                                transition: "all 0.18s ease",
                                                            }}
                                                            onMouseEnter={e => { if (!isDeleting) e.currentTarget.style.background = `${t.glow}36`; }}
                                                            onMouseLeave={e => { if (!isDeleting) e.currentTarget.style.background = `${t.glow}20`; }}
                                                        >
                                                            {isDeleting ? "Deleting…" : "Yes, delete"}
                                                        </button>
                                                        <button
                                                            onClick={() => setDeleteConfirmId(null)}
                                                            disabled={isDeleting}
                                                            style={{
                                                                background: "transparent",
                                                                border: `1px solid ${t.border}`,
                                                                borderRadius: "7px",
                                                                padding: "4px 10px",
                                                                fontSize: "0.74rem",
                                                                color: t.textMuted,
                                                                cursor: isDeleting ? "default" : "pointer",
                                                                transition: "all 0.18s ease",
                                                            }}
                                                            onMouseEnter={e => { e.currentTarget.style.color = t.textPrimary; }}
                                                            onMouseLeave={e => { e.currentTarget.style.color = t.textMuted; }}
                                                        >
                                                            Cancel
                                                        </button>
                                                    </div>
                                                </div>
                                            ) : (
                                                <>
                                                    <div style={{ display: "flex", alignItems: "center", gap: "8px", flex: "1 1 160px", minWidth: 0 }}>
                                                        <span style={{ fontSize: "0.82rem", color: t.textPrimary, textTransform: "capitalize", fontWeight: 500, flexShrink: 0 }}>
                                                            {entry.state}
                                                        </span>
                                                        {entry.note && (
                                                            <span style={{ fontSize: "0.74rem", color: t.textMuted, overflowWrap: "anywhere", wordBreak: "break-word" }}>— {entry.note}</span>
                                                        )}
                                                    </div>
                                                    <div style={{ display: "flex", alignItems: "center", gap: "8px", flexShrink: 0, marginLeft: "auto" }}>
                                                        <span style={{ fontSize: "0.72rem", color: t.textMuted }}>
                                                            {entry.timestamp?.slice(0, 10)}
                                                        </span>
                                                        <span style={{
                                                            fontSize: "0.7rem",
                                                            color: t.gold,
                                                            background: `${t.glow}14`,
                                                            borderRadius: "10px",
                                                            padding: "2px 9px",
                                                        }}>
                                                            {entry.intensity}/10
                                                        </span>
                                                        <button
                                                            onClick={() => setDeleteConfirmId(entryId)}
                                                            title="Delete check-in"
                                                            aria-label="Delete check-in"
                                                            style={{
                                                                background: "transparent",
                                                                border: "none",
                                                                cursor: "pointer",
                                                                padding: "4px 5px",
                                                                display: "inline-flex",
                                                                alignItems: "center",
                                                                justifyContent: "center",
                                                                color: t.textMuted,
                                                                borderRadius: "6px",
                                                                transition: "all 0.18s ease",
                                                                opacity: 0.65,
                                                            }}
                                                            onMouseEnter={e => {
                                                                e.currentTarget.style.color = t.gold;
                                                                e.currentTarget.style.background = `${t.glow}14`;
                                                                e.currentTarget.style.opacity = "1";
                                                            }}
                                                            onMouseLeave={e => {
                                                                e.currentTarget.style.color = t.textMuted;
                                                                e.currentTarget.style.background = "transparent";
                                                                e.currentTarget.style.opacity = "0.65";
                                                            }}
                                                        >
                                                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                                                <polyline points="3 6 5 6 21 6" />
                                                                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                                                            </svg>
                                                        </button>
                                                    </div>
                                                </>
                                            )}
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
};

export default MoodTab;
