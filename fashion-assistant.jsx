import { useState, useEffect, useCallback } from "react";

const API = "";

// ── Color swatches for display ──────────────────────────────────────────────
const COLOR_HEX = {
  black:"#1a1a1a", white:"#f8f7f4", gray:"#8a8a8a", charcoal:"#3d4249",
  red:"#c44536", blue:"#3d7bce", navy:"#2c3e6b", green:"#4a7c59",
  yellow:"#e8c547", orange:"#d4793a", pink:"#d4849a", purple:"#7b5ea7",
  brown:"#8b6242", beige:"#c8b89a", olive:"#7a8450", maroon:"#7a2131",
  teal:"#3d8b8b", cream:"#f0e8d8", tan:"#c4a87c", burgundy:"#722f37",
  khaki:"#b5a78c", denim:"#6b89b0", unknown:"#aaa",
};

const STYLE_LABELS = { casual:"Casual", formal:"Formal", smart_casual:"Smart Casual", sport:"Sport", streetwear:"Streetwear" };
const OCCASIONS = ["casual","work","event","date","sport","travel","party"];
const WEATHER_OPTS = ["hot","warm","cool","cold"];
const CLOTHING_TYPES = ["shirt","pants","jacket","shoes","accessory","dress","skirt","suit"];
const COLORS = Object.keys(COLOR_HEX).filter(c => c !== "unknown");
const PATTERNS = ["plain","striped","printed","checkered","floral","geometric","plaid"];

function ColorDot({ color }) {
  return <span style={{ display:"inline-block", width:14, height:14, borderRadius:"50%", backgroundColor: COLOR_HEX[color?.toLowerCase()] || "#aaa", border:"1px solid rgba(0,0,0,.12)", verticalAlign:"middle", marginRight:6 }} />;
}

function ScoreBadge({ score }) {
  const pct = Math.round(score * 100);
  const hue = Math.round(score * 120);
  return <span style={{ display:"inline-block", padding:"2px 10px", borderRadius:12, fontSize:12, fontWeight:700, color:`hsl(${hue},60%,28%)`, backgroundColor:`hsl(${hue},55%,90%)`, letterSpacing:.3 }}>{pct}%</span>;
}

// ── Tabs ─────────────────────────────────────────────────────────────────────
const TABS = [
  { id:"wardrobe", label:"Wardrobe", icon:"👔" },
  { id:"outfits",  label:"Outfits",  icon:"✨" },
  { id:"daily",    label:"Today",    icon:"📅" },
  { id:"gaps",     label:"Gaps",     icon:"🔍" },
  { id:"shop",     label:"Shop",     icon:"🛍️" },
  { id:"stats",    label:"Stats",    icon:"📊" },
];

export default function FashionAssistant() {
  const [tab, setTab] = useState("wardrobe");
  const [wardrobe, setWardrobe] = useState([]);
  const [loading, setLoading] = useState(false);
  const [styleMode, setStyleMode] = useState("casual");

  const fetchWardrobe = useCallback(async () => {
    try {
      const r = await fetch(`${API}/api/wardrobe/`);
      const d = await r.json();
      setWardrobe(d.items || []);
    } catch(e) { console.error(e); }
  }, []);

  useEffect(() => { fetchWardrobe(); }, [fetchWardrobe]);

  return (
    <div style={{ minHeight:"100vh", backgroundColor:"#f5f0eb", fontFamily:"'Instrument Serif', 'Georgia', serif" }}>
      <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=DM+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet" />

      {/* Header */}
      <header style={{ background:"linear-gradient(135deg, #2c3e6b 0%, #1a2744 100%)", padding:"32px 24px 24px", color:"#f5f0eb" }}>
        <div style={{ maxWidth:960, margin:"0 auto" }}>
          <h1 style={{ margin:0, fontSize:32, fontWeight:400, letterSpacing:-0.5 }}>
            <span style={{ fontStyle:"italic" }}>Smart</span> Fashion
          </h1>
          <p style={{ margin:"6px 0 0", fontSize:13, fontFamily:"'DM Sans',sans-serif", opacity:.7, letterSpacing:.5 }}>
            YOUR AI STYLE ASSISTANT — {wardrobe.length} PIECES IN WARDROBE
          </p>
        </div>
      </header>

      {/* Style Mode Selector */}
      <div style={{ maxWidth:960, margin:"0 auto", padding:"16px 24px 0" }}>
        <div style={{ display:"flex", gap:8, overflowX:"auto", paddingBottom:4 }}>
          {Object.entries(STYLE_LABELS).map(([k,v]) => (
            <button key={k} onClick={() => setStyleMode(k)} style={{
              padding:"6px 16px", borderRadius:20, border: k===styleMode ? "2px solid #2c3e6b" : "1px solid #c8b89a",
              background: k===styleMode ? "#2c3e6b" : "transparent",
              color: k===styleMode ? "#f5f0eb" : "#5a4e42",
              fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, cursor:"pointer", whiteSpace:"nowrap",
              transition:"all .2s",
            }}>{v}</button>
          ))}
        </div>
      </div>

      {/* Tabs */}
      <nav style={{ maxWidth:960, margin:"0 auto", padding:"12px 24px", display:"flex", gap:4, overflowX:"auto" }}>
        {TABS.map(t => (
          <button key={t.id} onClick={() => setTab(t.id)} style={{
            padding:"8px 14px", borderRadius:10, border:"none",
            background: t.id===tab ? "#2c3e6b" : "rgba(44,62,107,.06)",
            color: t.id===tab ? "#f5f0eb" : "#5a4e42",
            fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, cursor:"pointer", whiteSpace:"nowrap",
            transition:"all .15s",
          }}>{t.icon} {t.label}</button>
        ))}
      </nav>

      {/* Content */}
      <main style={{ maxWidth:960, margin:"0 auto", padding:"8px 24px 80px" }}>
        {tab === "wardrobe" && <WardrobeTab wardrobe={wardrobe} refresh={fetchWardrobe} loading={loading} setLoading={setLoading} />}
        {tab === "outfits" && <OutfitsTab styleMode={styleMode} />}
        {tab === "daily" && <DailyTab styleMode={styleMode} />}
        {tab === "gaps" && <GapsTab styleMode={styleMode} />}
        {tab === "shop" && <ShopTab styleMode={styleMode} />}
        {tab === "stats" && <StatsTab />}
      </main>
    </div>
  );
}

// ── WARDROBE TAB ─────────────────────────────────────────────────────────────
function WardrobeTab({ wardrobe, refresh, loading, setLoading }) {
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ clothing_type:"shirt", color_primary:"white", style:"casual", sub_type:"", pattern:"plain", name:"" });
  const [filter, setFilter] = useState("");

  const addItem = async () => {
    setLoading(true);
    const fd = new FormData();
    Object.entries(form).forEach(([k,v]) => { if(v) fd.append(k,v); });
    if (!form.name) fd.set("name", `${form.color_primary} ${form.sub_type || form.clothing_type}`);
    await fetch(`${API}/api/wardrobe/add`, { method:"POST", body:fd });
    setShowAdd(false);
    setForm({ clothing_type:"shirt", color_primary:"white", style:"casual", sub_type:"", pattern:"plain", name:"" });
    await refresh();
    setLoading(false);
  };

  const deleteItem = async (id) => {
    await fetch(`${API}/api/wardrobe/${id}`, { method:"DELETE" });
    refresh();
  };

  const toggleFav = async (id) => {
    await fetch(`${API}/api/wardrobe/${id}/favorite`, { method:"PATCH" });
    refresh();
  };

  const filtered = wardrobe.filter(i => !filter || i.clothing_type === filter);
  const grouped = {};
  filtered.forEach(i => {
    const s = i.clothing_type;
    if (!grouped[s]) grouped[s] = [];
    grouped[s].push(i);
  });

  return (
    <div>
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:16 }}>
        <h2 style={{ margin:0, fontSize:24, fontWeight:400 }}>Your Wardrobe</h2>
        <button onClick={() => setShowAdd(!showAdd)} style={{
          padding:"8px 20px", borderRadius:8, border:"none", background:"#2c3e6b", color:"#f5f0eb",
          fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, cursor:"pointer",
        }}>{showAdd ? "Cancel" : "+ Add Item"}</button>
      </div>

      {/* Filters */}
      <div style={{ display:"flex", gap:6, flexWrap:"wrap", marginBottom:16 }}>
        <button onClick={() => setFilter("")} style={{ ...chipStyle, background: !filter ? "#2c3e6b" : "transparent", color: !filter ? "#f5f0eb" : "#5a4e42", border: !filter ? "none" : "1px solid #c8b89a" }}>All</button>
        {CLOTHING_TYPES.map(t => (
          <button key={t} onClick={() => setFilter(t)} style={{ ...chipStyle, background: filter===t ? "#2c3e6b" : "transparent", color: filter===t ? "#f5f0eb" : "#5a4e42", border: filter===t ? "none" : "1px solid #c8b89a" }}>{t}</button>
        ))}
      </div>

      {/* Add Form */}
      {showAdd && (
        <div style={{ background:"#fff", borderRadius:16, padding:20, marginBottom:20, boxShadow:"0 2px 12px rgba(0,0,0,.06)" }}>
          <h3 style={{ margin:"0 0 12px", fontSize:16, fontFamily:"'DM Sans',sans-serif", fontWeight:600 }}>Add New Item</h3>
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:12 }}>
            <label style={labelStyle}>Type
              <select value={form.clothing_type} onChange={e => setForm({...form, clothing_type:e.target.value})} style={inputStyle}>
                {CLOTHING_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </label>
            <label style={labelStyle}>Sub-type
              <input value={form.sub_type} onChange={e => setForm({...form, sub_type:e.target.value})} placeholder="e.g. t-shirt, jeans" style={inputStyle} />
            </label>
            <label style={labelStyle}>Primary Color
              <select value={form.color_primary} onChange={e => setForm({...form, color_primary:e.target.value})} style={inputStyle}>
                {COLORS.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </label>
            <label style={labelStyle}>Style
              <select value={form.style} onChange={e => setForm({...form, style:e.target.value})} style={inputStyle}>
                {Object.entries(STYLE_LABELS).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </label>
            <label style={labelStyle}>Pattern
              <select value={form.pattern} onChange={e => setForm({...form, pattern:e.target.value})} style={inputStyle}>
                {PATTERNS.map(p => <option key={p} value={p}>{p}</option>)}
              </select>
            </label>
            <label style={labelStyle}>Name
              <input value={form.name} onChange={e => setForm({...form, name:e.target.value})} placeholder="Optional" style={inputStyle} />
            </label>
          </div>
          <button onClick={addItem} disabled={loading} style={{ marginTop:14, padding:"10px 28px", borderRadius:8, border:"none", background:"#2c3e6b", color:"#f5f0eb", fontFamily:"'DM Sans',sans-serif", fontSize:14, fontWeight:600, cursor:"pointer" }}>
            {loading ? "Adding…" : "Add to Wardrobe"}
          </button>
        </div>
      )}

      {/* Items Grid */}
      {Object.entries(grouped).map(([type, items]) => (
        <div key={type} style={{ marginBottom:24 }}>
          <h3 style={{ fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1.5, marginBottom:10 }}>{type}s ({items.length})</h3>
          <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fill, minmax(200px, 1fr))", gap:12 }}>
            {items.map(item => (
              <div key={item.id} style={{ background:"#fff", borderRadius:14, padding:16, boxShadow:"0 1px 8px rgba(0,0,0,.04)", position:"relative", transition:"transform .15s", cursor:"default" }}>
                <div style={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start" }}>
                  <div style={{ width:42, height:42, borderRadius:10, backgroundColor: COLOR_HEX[item.color_primary] || "#ddd", border:"1px solid rgba(0,0,0,.08)", flexShrink:0 }} />
                  <div style={{ display:"flex", gap:4 }}>
                    <button onClick={() => toggleFav(item.id)} style={{ background:"none", border:"none", fontSize:16, cursor:"pointer", padding:2 }}>{item.is_favorite ? "★" : "☆"}</button>
                    <button onClick={() => deleteItem(item.id)} style={{ background:"none", border:"none", fontSize:13, cursor:"pointer", color:"#c44536", padding:2 }}>✕</button>
                  </div>
                </div>
                <p style={{ margin:"10px 0 2px", fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:600, color:"#2a2420" }}>{item.name || item.clothing_type}</p>
                <p style={{ margin:0, fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72" }}>
                  {item.sub_type && <span>{item.sub_type} · </span>}
                  {item.pattern !== "plain" && <span>{item.pattern} · </span>}
                  {STYLE_LABELS[item.style] || item.style}
                </p>
              </div>
            ))}
          </div>
        </div>
      ))}
      {filtered.length === 0 && <p style={{ textAlign:"center", color:"#8a7d72", fontFamily:"'DM Sans',sans-serif", padding:40 }}>No items found. Add some clothing to get started!</p>}
    </div>
  );
}

// ── OUTFITS TAB ──────────────────────────────────────────────────────────────
function OutfitsTab({ styleMode }) {
  const [outfits, setOutfits] = useState([]);
  const [occasion, setOccasion] = useState("casual");
  const [weather, setWeather] = useState("");
  const [loading, setLoading] = useState(false);

  const generate = async () => {
    setLoading(true);
    const params = new URLSearchParams({ style_mode:styleMode, occasion, max_results:"6" });
    if (weather) params.set("weather", weather);
    const r = await fetch(`${API}/api/outfits/generate?${params}`);
    const d = await r.json();
    setOutfits(d.outfits || []);
    setLoading(false);
  };

  const sendFeedback = async (outfit, fb) => {
    const ids = outfit.items.map(i => i.id).join(",");
    await fetch(`${API}/api/outfits/feedback?item_ids=${ids}&feedback=${fb}&occasion=${occasion}&style_mode=${styleMode}`, { method:"POST" });
  };

  return (
    <div>
      <h2 style={{ margin:"0 0 16px", fontSize:24, fontWeight:400 }}>Outfit <span style={{ fontStyle:"italic" }}>Generator</span></h2>

      <div style={{ display:"flex", gap:10, flexWrap:"wrap", marginBottom:16, alignItems:"end" }}>
        <label style={labelStyle}>Occasion
          <select value={occasion} onChange={e => setOccasion(e.target.value)} style={inputStyle}>
            {OCCASIONS.map(o => <option key={o} value={o}>{o}</option>)}
          </select>
        </label>
        <label style={labelStyle}>Weather
          <select value={weather} onChange={e => setWeather(e.target.value)} style={inputStyle}>
            <option value="">Any</option>
            {WEATHER_OPTS.map(w => <option key={w} value={w}>{w}</option>)}
          </select>
        </label>
        <button onClick={generate} disabled={loading} style={{
          padding:"10px 24px", borderRadius:8, border:"none", background:"#2c3e6b", color:"#f5f0eb",
          fontFamily:"'DM Sans',sans-serif", fontSize:14, fontWeight:600, cursor:"pointer", alignSelf:"flex-end",
        }}>{loading ? "Generating…" : "Generate Outfits ✨"}</button>
      </div>

      {outfits.length > 0 && (
        <div style={{ display:"grid", gap:16 }}>
          {outfits.map((outfit, idx) => (
            <div key={idx} style={{ background:"#fff", borderRadius:16, padding:20, boxShadow:"0 2px 12px rgba(0,0,0,.05)" }}>
              <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:14 }}>
                <div style={{ display:"flex", alignItems:"center", gap:10 }}>
                  <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:700, color:"#8a7d72" }}>OUTFIT {idx+1}</span>
                  <ScoreBadge score={outfit.score} />
                </div>
                <div style={{ display:"flex", gap:6 }}>
                  <button onClick={() => sendFeedback(outfit,"liked")} style={fbBtnStyle}>👍</button>
                  <button onClick={() => sendFeedback(outfit,"disliked")} style={fbBtnStyle}>👎</button>
                </div>
              </div>
              <div style={{ display:"flex", gap:10, flexWrap:"wrap" }}>
                {outfit.items.map((item, j) => (
                  <div key={j} style={{ display:"flex", alignItems:"center", gap:8, background:"#f5f0eb", borderRadius:10, padding:"8px 14px" }}>
                    <ColorDot color={item.color_primary} />
                    <div>
                      <div style={{ fontSize:13, fontFamily:"'DM Sans',sans-serif", fontWeight:600 }}>{item.name || item.clothing_type}</div>
                      <div style={{ fontSize:11, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72" }}>{item.sub_type || item.clothing_type}</div>
                    </div>
                  </div>
                ))}
              </div>
              {outfit.notes && <p style={{ margin:"10px 0 0", fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#7a8450", fontStyle:"italic" }}>{outfit.notes}</p>}
            </div>
          ))}
        </div>
      )}
      {outfits.length === 0 && !loading && <p style={{ textAlign:"center", color:"#8a7d72", fontFamily:"'DM Sans',sans-serif", padding:40 }}>Hit "Generate" to create outfit combinations from your wardrobe.</p>}
    </div>
  );
}

// ── DAILY TAB ────────────────────────────────────────────────────────────────
function DailyTab({ styleMode }) {
  const [daily, setDaily] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetch_daily = async () => {
    setLoading(true);
    const r = await fetch(`${API}/api/outfits/daily?style_mode=${styleMode}&occasion=casual`);
    setDaily(await r.json());
    setLoading(false);
  };

  useEffect(() => { fetch_daily(); }, [styleMode]);

  if (loading) return <p style={{ textAlign:"center", color:"#8a7d72", fontFamily:"'DM Sans',sans-serif", padding:40 }}>Picking today's look…</p>;

  const outfit = daily?.outfit;
  if (!outfit || daily?.error) return (
    <div style={{ textAlign:"center", padding:40 }}>
      <p style={{ color:"#8a7d72", fontFamily:"'DM Sans',sans-serif" }}>{daily?.error || "No outfit available"}</p>
      <button onClick={fetch_daily} style={{ marginTop:12, padding:"10px 24px", borderRadius:8, border:"none", background:"#2c3e6b", color:"#f5f0eb", fontFamily:"'DM Sans',sans-serif", cursor:"pointer" }}>Try Again</button>
    </div>
  );

  return (
    <div>
      <div style={{ textAlign:"center", marginBottom:24 }}>
        <h2 style={{ margin:0, fontSize:28, fontWeight:400 }}>Today's <span style={{ fontStyle:"italic" }}>Look</span></h2>
        <p style={{ fontFamily:"'DM Sans',sans-serif", fontSize:13, color:"#8a7d72" }}>{daily.date} · {STYLE_LABELS[daily.style_mode] || daily.style_mode} · {daily.occasion}</p>
      </div>

      <div style={{ background:"#fff", borderRadius:20, padding:28, boxShadow:"0 4px 20px rgba(0,0,0,.06)", maxWidth:480, margin:"0 auto" }}>
        <div style={{ display:"flex", justifyContent:"center", marginBottom:20 }}>
          <ScoreBadge score={outfit.score} />
        </div>

        {/* Color strip */}
        <div style={{ display:"flex", justifyContent:"center", gap:4, marginBottom:20 }}>
          {outfit.items.map((item, i) => (
            <div key={i} style={{ width:32, height:32, borderRadius:"50%", backgroundColor: COLOR_HEX[item.color_primary] || "#ddd", border:"2px solid #f5f0eb", boxShadow:"0 1px 4px rgba(0,0,0,.1)" }} />
          ))}
        </div>

        {outfit.items.map((item, i) => (
          <div key={i} style={{ display:"flex", alignItems:"center", gap:14, padding:"12px 0", borderBottom: i < outfit.items.length-1 ? "1px solid #ebe5de" : "none" }}>
            <div style={{ width:44, height:44, borderRadius:12, backgroundColor: COLOR_HEX[item.color_primary] || "#ddd", border:"1px solid rgba(0,0,0,.06)", flexShrink:0 }} />
            <div>
              <div style={{ fontSize:15, fontFamily:"'DM Sans',sans-serif", fontWeight:600, color:"#2a2420" }}>{item.name}</div>
              <div style={{ fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72" }}>
                {item.color_primary} · {item.sub_type || item.clothing_type} · {item.pattern}
              </div>
            </div>
          </div>
        ))}

        <button onClick={fetch_daily} style={{ width:"100%", marginTop:20, padding:"12px 0", borderRadius:10, border:"none", background:"linear-gradient(135deg, #2c3e6b, #3d5a9e)", color:"#f5f0eb", fontFamily:"'DM Sans',sans-serif", fontSize:14, fontWeight:600, cursor:"pointer" }}>
          Shuffle ↻
        </button>
      </div>
    </div>
  );
}

// ── GAPS TAB ─────────────────────────────────────────────────────────────────
function GapsTab({ styleMode }) {
  const [gaps, setGaps] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const r = await fetch(`${API}/api/outfits/missing?style_mode=${styleMode}`);
      const d = await r.json();
      setGaps(d.missing_items || []);
      setLoading(false);
    })();
  }, [styleMode]);

  const pColor = { high:"#c44536", medium:"#d4793a", low:"#7a8450" };

  return (
    <div>
      <h2 style={{ margin:"0 0 16px", fontSize:24, fontWeight:400 }}>Wardrobe <span style={{ fontStyle:"italic" }}>Gaps</span></h2>
      {loading && <p style={{ color:"#8a7d72", fontFamily:"'DM Sans',sans-serif" }}>Analyzing…</p>}
      {!loading && gaps.length === 0 && <p style={{ color:"#7a8450", fontFamily:"'DM Sans',sans-serif", padding:20, textAlign:"center" }}>Your wardrobe is well-rounded for {STYLE_LABELS[styleMode]} style!</p>}
      <div style={{ display:"grid", gap:12 }}>
        {gaps.map((g, i) => (
          <div key={i} style={{ background:"#fff", borderRadius:14, padding:18, boxShadow:"0 1px 8px rgba(0,0,0,.04)", borderLeft:`4px solid ${pColor[g.priority] || "#aaa"}` }}>
            <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:6 }}>
              <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:14, fontWeight:600, color:"#2a2420", textTransform:"capitalize" }}>{g.category}</span>
              <span style={{ fontSize:11, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color: pColor[g.priority], textTransform:"uppercase", letterSpacing:1 }}>{g.priority}</span>
            </div>
            <p style={{ margin:"0 0 8px", fontSize:13, fontFamily:"'DM Sans',sans-serif", color:"#5a4e42" }}>{g.suggestion}</p>
            <div style={{ display:"flex", gap:6, flexWrap:"wrap" }}>
              {(g.recommended_items||[]).map((item, j) => (
                <span key={j} style={{ padding:"3px 10px", borderRadius:6, background:"#f5f0eb", fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#5a4e42" }}>{item}</span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── SHOP TAB ─────────────────────────────────────────────────────────────────
function ShopTab({ styleMode }) {
  const [query, setQuery] = useState("");
  const [budget, setBudget] = useState(150);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState(null);

  const search = async () => {
    if (!query.trim()) return;
    setLoading(true);
    const r = await fetch(`${API}/api/shopping/search?query=${encodeURIComponent(query)}&style=${styleMode}&budget_max=${budget}`);
    setResults(await r.json());
    setLoading(false);
  };

  const smartSuggest = async () => {
    setLoading(true);
    const r = await fetch(`${API}/api/shopping/suggestions?style_mode=${styleMode}&budget_max=${budget}`);
    setSuggestions(await r.json());
    setLoading(false);
  };

  return (
    <div>
      <h2 style={{ margin:"0 0 16px", fontSize:24, fontWeight:400 }}>Smart <span style={{ fontStyle:"italic" }}>Shopping</span></h2>

      <div style={{ display:"flex", gap:10, marginBottom:16, flexWrap:"wrap" }}>
        <input value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key==="Enter" && search()} placeholder="Search… e.g. navy blazer" style={{ ...inputStyle, flex:1, minWidth:180 }} />
        <label style={{ ...labelStyle, width:100 }}>Budget
          <input type="number" value={budget} onChange={e => setBudget(+e.target.value)} style={inputStyle} />
        </label>
        <button onClick={search} disabled={loading} style={{ padding:"10px 20px", borderRadius:8, border:"none", background:"#2c3e6b", color:"#f5f0eb", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, cursor:"pointer", alignSelf:"flex-end" }}>Search</button>
        <button onClick={smartSuggest} disabled={loading} style={{ padding:"10px 20px", borderRadius:8, border:"1px solid #2c3e6b", background:"transparent", color:"#2c3e6b", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, cursor:"pointer", alignSelf:"flex-end" }}>Smart Suggest</button>
      </div>

      {loading && <p style={{ color:"#8a7d72", fontFamily:"'DM Sans',sans-serif" }}>Searching…</p>}

      {results && (
        <div style={{ marginBottom:24 }}>
          <h3 style={{ fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1 }}>Search Results</h3>
          <div style={{ display:"grid", gap:10 }}>
            {(results.results||[]).map((p, i) => (
              <a key={i} href={p.link} target="_blank" rel="noopener noreferrer" style={{ display:"flex", justifyContent:"space-between", alignItems:"center", background:"#fff", borderRadius:12, padding:"14px 18px", boxShadow:"0 1px 6px rgba(0,0,0,.04)", textDecoration:"none", color:"inherit" }}>
                <div>
                  <div style={{ fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:600, color:"#2a2420" }}>{p.product_name}</div>
                  <div style={{ fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72" }}>{p.store}</div>
                </div>
                <span style={{ fontSize:16, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#2c3e6b" }}>${p.price}</span>
              </a>
            ))}
          </div>
        </div>
      )}

      {suggestions && suggestions.shopping_suggestions && (
        <div>
          <h3 style={{ fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1 }}>Smart Suggestions</h3>
          {suggestions.shopping_suggestions.map((sg, i) => (
            <div key={i} style={{ background:"#fff", borderRadius:14, padding:16, marginBottom:12, boxShadow:"0 1px 8px rgba(0,0,0,.04)" }}>
              <div style={{ fontSize:13, fontFamily:"'DM Sans',sans-serif", fontWeight:600, color:"#5a4e42", marginBottom:8 }}>
                {sg.search_item} <span style={{ color:"#8a7d72" }}>for {sg.for_category}</span>
              </div>
              {(sg.products||[]).map((p, j) => (
                <a key={j} href={p.link} target="_blank" rel="noopener noreferrer" style={{ display:"flex", justifyContent:"space-between", alignItems:"center", padding:"8px 12px", borderRadius:8, background:"#f5f0eb", marginBottom:4, textDecoration:"none", color:"inherit" }}>
                  <span style={{ fontSize:13, fontFamily:"'DM Sans',sans-serif" }}>{p.store}</span>
                  <span style={{ fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#2c3e6b" }}>${p.price}</span>
                </a>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── STATS TAB ────────────────────────────────────────────────────────────────
function StatsTab() {
  const [stats, setStats] = useState(null);
  const [prefs, setPrefs] = useState(null);

  useEffect(() => {
    (async () => {
      const [r1, r2] = await Promise.all([
        fetch(`${API}/api/outfits/analytics`),
        fetch(`${API}/api/outfits/preferences`),
      ]);
      setStats(await r1.json());
      setPrefs(await r2.json());
    })();
  }, []);

  if (!stats) return <p style={{ color:"#8a7d72", fontFamily:"'DM Sans',sans-serif" }}>Loading…</p>;

  const maxCount = Math.max(...Object.values(stats.by_type || {}), 1);

  return (
    <div>
      <h2 style={{ margin:"0 0 20px", fontSize:24, fontWeight:400 }}>Wardrobe <span style={{ fontStyle:"italic" }}>Analytics</span></h2>

      {/* Summary */}
      <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fill, minmax(140px, 1fr))", gap:12, marginBottom:24 }}>
        {[
          { label:"Total Pieces", val:stats.total_items },
          { label:"Favorites", val:stats.favorites },
          { label:"Categories", val:Object.keys(stats.by_type||{}).length },
          { label:"Colors", val:Object.keys(stats.by_color||{}).length },
        ].map((s, i) => (
          <div key={i} style={{ background:"#fff", borderRadius:14, padding:"18px 16px", textAlign:"center", boxShadow:"0 1px 8px rgba(0,0,0,.04)" }}>
            <div style={{ fontSize:28, fontWeight:400, color:"#2c3e6b" }}>{s.val}</div>
            <div style={{ fontSize:12, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72", fontWeight:600, textTransform:"uppercase", letterSpacing:1, marginTop:4 }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* By Type chart */}
      <div style={{ background:"#fff", borderRadius:16, padding:20, marginBottom:16, boxShadow:"0 1px 8px rgba(0,0,0,.04)" }}>
        <h3 style={{ margin:"0 0 14px", fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1 }}>By Category</h3>
        {Object.entries(stats.by_type||{}).sort((a,b) => b[1]-a[1]).map(([type, count]) => (
          <div key={type} style={{ display:"flex", alignItems:"center", gap:10, marginBottom:8 }}>
            <span style={{ width:80, fontSize:13, fontFamily:"'DM Sans',sans-serif", color:"#5a4e42", textTransform:"capitalize" }}>{type}</span>
            <div style={{ flex:1, height:22, background:"#ebe5de", borderRadius:6, overflow:"hidden" }}>
              <div style={{ height:"100%", width:`${(count/maxCount)*100}%`, background:"linear-gradient(90deg, #2c3e6b, #3d5a9e)", borderRadius:6, transition:"width .5s" }} />
            </div>
            <span style={{ fontSize:13, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#2c3e6b", width:24, textAlign:"right" }}>{count}</span>
          </div>
        ))}
      </div>

      {/* Colors */}
      <div style={{ background:"#fff", borderRadius:16, padding:20, marginBottom:16, boxShadow:"0 1px 8px rgba(0,0,0,.04)" }}>
        <h3 style={{ margin:"0 0 14px", fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1 }}>Color Palette</h3>
        <div style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
          {Object.entries(stats.by_color||{}).sort((a,b) => b[1]-a[1]).map(([color, count]) => (
            <div key={color} style={{ display:"flex", alignItems:"center", gap:6, background:"#f5f0eb", borderRadius:8, padding:"6px 12px" }}>
              <ColorDot color={color} />
              <span style={{ fontSize:12, fontFamily:"'DM Sans',sans-serif", fontWeight:600 }}>{color}</span>
              <span style={{ fontSize:11, fontFamily:"'DM Sans',sans-serif", color:"#8a7d72" }}>×{count}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Preferences */}
      {prefs?.stored && (
        <div style={{ background:"#fff", borderRadius:16, padding:20, boxShadow:"0 1px 8px rgba(0,0,0,.04)" }}>
          <h3 style={{ margin:"0 0 14px", fontSize:14, fontFamily:"'DM Sans',sans-serif", fontWeight:700, color:"#8a7d72", textTransform:"uppercase", letterSpacing:1 }}>Learned Preferences</h3>
          <div style={{ fontSize:13, fontFamily:"'DM Sans',sans-serif", color:"#5a4e42", lineHeight:1.8 }}>
            {prefs.stored.favorite_colors?.length > 0 && <p style={{ margin:"0 0 4px" }}>Favorite colors: {prefs.stored.favorite_colors.join(", ")}</p>}
            {prefs.stored.preferred_styles?.length > 0 && <p style={{ margin:"0 0 4px" }}>Preferred styles: {prefs.stored.preferred_styles.join(", ")}</p>}
            {prefs.stored.avoided_colors?.length > 0 && <p style={{ margin:"0 0 4px" }}>Avoided colors: {prefs.stored.avoided_colors.join(", ")}</p>}
            <p style={{ margin:0 }}>Default mode: {STYLE_LABELS[prefs.stored.default_style_mode] || prefs.stored.default_style_mode}</p>
          </div>
        </div>
      )}
    </div>
  );
}

// ── Shared styles ────────────────────────────────────────────────────────────
const chipStyle = { padding:"5px 12px", borderRadius:6, fontSize:12, fontFamily:"'DM Sans',sans-serif", fontWeight:600, cursor:"pointer", transition:"all .15s" };
const labelStyle = { display:"flex", flexDirection:"column", gap:4, fontSize:12, fontFamily:"'DM Sans',sans-serif", fontWeight:600, color:"#8a7d72" };
const inputStyle = { padding:"8px 12px", borderRadius:8, border:"1px solid #d5cdc3", fontFamily:"'DM Sans',sans-serif", fontSize:13, color:"#2a2420", background:"#fff", outline:"none" };
const fbBtnStyle = { padding:"4px 10px", borderRadius:8, border:"1px solid #d5cdc3", background:"#fff", cursor:"pointer", fontSize:14 };
