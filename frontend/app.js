// React + Babel Standalone Front-end Dashboard

const { useState, useEffect } = React;

function App() {
  const [activeTab, setActiveTab] = useState("orchestrate");
  
  // State for Orchestrate Tab
  const [orchUrl, setOrchUrl] = useState("https://tez.health/");
  const [orchLoc, setOrchLoc] = useState("Bengaluru");
  const [orchPages, setOrchPages] = useState(3);
  const [orchResults, setOrchResults] = useState(5);
  const [orchLoading, setOrchLoading] = useState(false);
  const [orchProgress, setOrchProgress] = useState(-1);
  const [orchError, setOrchError] = useState(null);
  const [orchReport, setOrchReport] = useState(null);

  // State for Competitor Discovery Tab
  const [discUrl, setDiscUrl] = useState("https://tez.health/");
  const [discLoc, setDiscLoc] = useState("Bengaluru");
  const [discResults, setDiscResults] = useState(10);
  const [discProvider, setDiscProvider] = useState("hybrid");
  const [discLoading, setDiscLoading] = useState(false);
  const [discError, setDiscError] = useState(null);
  const [discOutput, setDiscOutput] = useState(null);

  // State for Crawler Tab
  const [crawlUrl, setCrawlUrl] = useState("https://tez.health/");
  const [crawlPages, setCrawlPages] = useState(3);
  const [crawlFollow, setCrawlFollow] = useState(true);
  const [crawlCache, setCrawlCache] = useState(true);
  const [crawlProvider, setCrawlProvider] = useState("firecrawl");
  const [crawlStrategy, setCrawlStrategy] = useState("full_site");
  const [crawlLoading, setCrawlLoading] = useState(false);
  const [crawlError, setCrawlError] = useState(null);
  const [crawlOutput, setCrawlOutput] = useState(null);
  const [expandedCrawlPage, setExpandedCrawlPage] = useState(null);

  // State for Analyze Tab
  const [analUrl, setAnalUrl] = useState("https://tez.health/");
  const [analComps, setAnalComps] = useState("https://www.portea.com/\nhttps://sukinohealthcare.com/");
  const [analLoading, setAnalLoading] = useState(false);
  const [analError, setAnalError] = useState(null);
  const [analOutput, setAnalOutput] = useState(null);

  // Stages for the animated orchestration tracker
  const stages = [
    { title: "Target Crawl", desc: "Extracting homepage layout" },
    { title: "Competitor Discovery", desc: "Finding local competitors via search" },
    { title: "SEO Audit", desc: "Analyzing metadata and headings" },
    { title: "Tech Detection", desc: "Scanning raw HTML signatures" },
    { title: "Feature Extraction", desc: "Mapping business capabilities" },
    { title: "Insights & Recs", desc: "Generating content gaps and actions" },
    { title: "Report Compiler", desc: "Grounded LLM report compilation" }
  ];

  // Simulates progress steps while the single API request is executing in the background
  useEffect(() => {
    let timer;
    if (orchLoading && orchProgress < stages.length - 1) {
      const intervals = [3000, 7000, 4000, 4000, 4000, 4000, 6000];
      const nextDelay = intervals[orchProgress] || 4000;
      
      timer = setTimeout(() => {
        setOrchProgress(prev => prev + 1);
      }, nextDelay);
    }
    return () => clearTimeout(timer);
  }, [orchLoading, orchProgress]);

  // Handler for Orchestrator Tab
  const handleOrchSubmit = async (e) => {
    e.preventDefault();
    if (!orchUrl) return;

    setOrchLoading(true);
    setOrchError(null);
    setOrchReport(null);
    setOrchProgress(0);

    try {
      const response = await fetch("http://localhost:8000/api/v1/orchestrate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: orchUrl,
          max_pages: parseInt(orchPages),
          max_results: parseInt(orchResults),
          location: orchLoc || null
        })
      });

      if (!response.ok) throw new Error(`Server returned error: ${response.statusText}`);
      const data = await response.json();
      if (data.status === "failed") throw new Error(data.error || "Intelligence report orchestration failed.");
      
      setOrchReport(data.report);
      setOrchProgress(stages.length - 1);
    } catch (err) {
      setOrchError(err.message || "Failed to run orchestration.");
    } finally {
      setOrchLoading(false);
    }
  };

  // Handler for Competitor Discovery Tab
  const handleDiscSubmit = async (e) => {
    e.preventDefault();
    if (!discUrl) return;

    setDiscLoading(true);
    setDiscError(null);
    setDiscOutput(null);

    try {
      const response = await fetch("http://localhost:8000/api/v1/competitors/discover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: discUrl,
          max_results: parseInt(discResults),
          provider: discProvider,
          location: discLoc || null
        })
      });

      if (!response.ok) throw new Error(`Server returned error: ${response.statusText}`);
      const data = await response.json();
      setDiscOutput(data);
    } catch (err) {
      setDiscError(err.message || "Failed to discover competitors.");
    } finally {
      setDiscLoading(false);
    }
  };

  // Handler for Web Crawler Tab
  const handleCrawlSubmit = async (e) => {
    e.preventDefault();
    if (!crawlUrl) return;

    setCrawlLoading(true);
    setCrawlError(null);
    setCrawlOutput(null);

    try {
      const response = await fetch("http://localhost:8000/api/v1/crawler/crawl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: crawlUrl,
          max_pages: parseInt(crawlPages),
          follow_links: crawlFollow,
          provider: crawlProvider,
          strategy: crawlStrategy,
          use_cache: crawlCache
        })
      });

      if (!response.ok) throw new Error(`Server returned error: ${response.statusText}`);
      const data = await response.json();
      setCrawlOutput(data);
    } catch (err) {
      setCrawlError(err.message || "Failed to crawl target site.");
    } finally {
      setCrawlLoading(false);
    }
  };

  // Handler for Analyze Tab
  const handleAnalSubmit = async (e) => {
    e.preventDefault();
    if (!analUrl) return;

    setAnalLoading(true);
    setAnalError(null);
    setAnalOutput(null);

    const compList = analComps
      .split("\n")
      .map(x => x.trim())
      .filter(x => x.length > 0);

    try {
      const response = await fetch("http://localhost:8000/api/v1/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: analUrl,
          competitors: compList
        })
      });

      if (!response.ok) throw new Error(`Server returned error: ${response.statusText}`);
      const data = await response.json();
      setAnalOutput(data);
    } catch (err) {
      setAnalError(err.message || "Failed to start analysis run.");
    } finally {
      setAnalLoading(false);
    }
  };

  // Helper to draw radial score progress indicator
  const renderRadialScore = (score, title, colorClass) => {
    const radius = 36;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - ((score || 0) / 100) * circumference;

    return (
      <div className="score-widget">
        <div className="score-radial">
          <svg className="score-svg">
            <circle className="score-circle-bg" cx="45" cy="45" r={radius} />
            <circle 
              className="score-circle-fill" 
              cx="45" 
              cy="45" 
              r={radius} 
              stroke={colorClass}
              strokeDasharray={circumference}
              strokeDashoffset={offset}
            />
          </svg>
          <span className="score-value">{Math.round(score || 0)}</span>
        </div>
        <span className="score-title">{title}</span>
      </div>
    );
  };

  // Unified SaaS metrics dashboard renderer
  const renderReportDashboard = (report) => {
    if (!report) return null;

    const targetOverall = report.overall_score?.score ?? report.target_overall_score ?? 0;
    const targetFeature = report.feature_analysis?.score ?? (report.target_feature_score ? report.target_feature_score * 33.3 : 0);
    const targetTech = report.technology_analysis?.score ?? (report.target_technology_score ? report.target_technology_score * 100 : 0);
    const targetSeo = report.seo_analysis?.score ?? report.target_seo_score ?? 0;

    return (
      <div className="dashboard-grid" style={{ marginTop: "2rem" }}>
        <div className="main-column">
          <section className="glass-card scores-card">
            <h3>Target Summary Ratings</h3>
            <div className="scores-container">
              {renderRadialScore(targetOverall, "Overall Score", "var(--accent-primary)")}
              {renderRadialScore(targetFeature, "Features (Detected)", "var(--accent-secondary)")}
              {renderRadialScore(targetTech, "Tech Stack", "var(--accent-success)")}
              {renderRadialScore(targetSeo, "SEO Score", "var(--accent-warning)")}
            </div>
          </section>

          <section className="glass-card">
            <h3>Executive Insights</h3>
            <div className="summary-content" style={{ marginTop: "1rem" }}>
              <p>{report.summary || "No executive summary compiled."}</p>
            </div>
          </section>

          {/* SEO Audits Checklist */}
          {report.seo_analysis?.checks && (
            <section className="glass-card">
              <h3>🔍 SEO Structural Checks Matrix</h3>
              <div style={{ overflowX: "auto", marginTop: "1rem" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left", fontSize: "0.85rem" }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
                      <th style={{ padding: "0.8rem" }}>Website</th>
                      {report.seo_analysis.checks.map((check, chIdx) => (
                        <th key={chIdx} style={{ padding: "0.8rem", textAlign: "center" }}>
                          {check.name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {/* Target Row */}
                    <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}>
                      <td style={{ padding: "0.8rem", color: "var(--accent-primary)", fontWeight: "bold" }}>
                        Target (Your Site)
                      </td>
                      {report.seo_analysis.checks.map((check, chIdx) => (
                        <td key={chIdx} style={{ padding: "0.8rem", textAlign: "center" }}>
                          <span className="comp-badge" style={{ 
                            background: check.status === "PASS" ? "rgba(16, 185, 129, 0.1)" : "rgba(239, 68, 68, 0.1)",
                            color: check.status === "PASS" ? "#34d399" : "#f87171",
                            borderColor: check.status === "PASS" ? "rgba(16, 185, 129, 0.3)" : "rgba(239, 68, 68, 0.3)",
                            fontSize: "0.7rem",
                            padding: "0.15rem 0.4rem"
                          }}>
                            {check.status}
                          </span>
                        </td>
                      ))}
                    </tr>

                    {/* Competitor Rows */}
                    {report.competitor_analysis?.map((comp, cidx) => (
                      <tr key={cidx} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}>
                        <td style={{ padding: "0.8rem", color: "var(--text-primary)", fontWeight: "500" }}>
                          {comp.name.replace("https://", "").replace("www.", "").split("/")[0]}
                        </td>
                        {report.seo_analysis.checks.map((check, chIdx) => {
                          const isSEOPerfect = comp.scores?.seo >= 100.0;
                          let compStatus = "PASS";
                          if (!isSEOPerfect) {
                            const checkLower = check.name.toLowerCase();
                            const hasGap = comp.seo_gap?.some(gap => gap.toLowerCase().includes(checkLower));
                            if (hasGap) compStatus = "FAIL";
                          }

                          return (
                            <td key={chIdx} style={{ padding: "0.8rem", textAlign: "center" }}>
                              <span className="comp-badge" style={{ 
                                background: compStatus === "PASS" ? "rgba(16, 185, 129, 0.1)" : "rgba(239, 68, 68, 0.1)",
                                color: compStatus === "PASS" ? "#34d399" : "#f87171",
                                borderColor: compStatus === "PASS" ? "rgba(16, 185, 129, 0.3)" : "rgba(239, 68, 68, 0.3)",
                                fontSize: "0.7rem",
                                padding: "0.15rem 0.4rem"
                              }}>
                                {compStatus}
                              </span>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Actionable Diagnostics List below the table for Target's failed checks */}
              <div style={{ marginTop: "1.5rem", display: "flex", flexDirection: "column", gap: "0.8rem" }}>
                <h4 style={{ color: "var(--text-primary)", fontSize: "0.9rem", borderBottom: "1px solid rgba(255,255,255,0.05)", paddingBottom: "0.5rem" }}>
                  🔧 Target Actionable Diagnostics
                </h4>
                {report.seo_analysis.checks.map((check, chIdx) => (
                  <div key={chIdx} style={{ fontSize: "0.85rem", display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <strong>{check.name}:</strong>
                      <span className="comp-badge" style={{ 
                        background: check.status === "PASS" ? "rgba(16, 185, 129, 0.1)" : "rgba(239, 68, 68, 0.1)",
                        color: check.status === "PASS" ? "#34d399" : "#f87171",
                        borderColor: check.status === "PASS" ? "rgba(16, 185, 129, 0.3)" : "rgba(239, 68, 68, 0.3)",
                        fontSize: "0.65rem",
                        padding: "0.05rem 0.3rem"
                      }}>
                        {check.status}
                      </span>
                      <span style={{ color: "var(--text-muted)", fontSize: "0.75rem" }}>({check.points}/10 points)</span>
                    </div>
                    <div style={{ color: "var(--text-secondary)", paddingLeft: "1rem" }}>{check.evidence}</div>
                    {check.status === "FAIL" && check.recommendation && (
                      <div style={{ color: "var(--accent-warning)", paddingLeft: "1rem" }}>
                        💡 <strong>Recommendation:</strong> {check.recommendation}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Technology Stack Grid */}
          {report.technology_analysis && (
            <section className="glass-card">
              <h3>🛠️ Technology Audit & Stack Gaps</h3>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem", marginTop: "1rem" }}>
                <div>
                  <h4 style={{ color: "var(--text-primary)", fontSize: "0.9rem" }}>Detected Stack</h4>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "0.5rem" }}>
                    {report.technology_analysis.detected?.map((tech, tidx) => (
                      <span key={tidx} className="badge-tag" style={{ border: "1px solid rgba(34, 211, 238, 0.3)", background: "rgba(34, 211, 238, 0.08)" }}>
                        ⚙️ {tech.name} ({(tech.confidence * 100).toFixed(0)}% confidence)
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h4 style={{ color: "var(--text-primary)", fontSize: "0.9rem" }}>Missing Core Tech</h4>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "0.5rem" }}>
                    {report.technology_analysis.missing?.map((tech, tidx) => (
                      <span key={tidx} className="badge-tag missing-tag">
                        ❌ {tech}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
              {report.technology_analysis.recommendations && (
                <div style={{ marginTop: "1.2rem", borderTop: "1px solid rgba(255,255,255,0.05)", paddingTop: "0.8rem" }}>
                  <h4 style={{ color: "var(--text-primary)", fontSize: "0.9rem" }}>Stack Recommendations</h4>
                  <ul style={{ paddingLeft: "1.2rem", marginTop: "0.5rem", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                    {report.technology_analysis.recommendations.map((rec, ridx) => (
                      <li key={ridx} style={{ marginBottom: "0.25rem" }}>{rec}</li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {/* Gap Analysis Cards */}
          {report.gap_analysis && (
            <section className="glass-card">
              <h3>📊 Competitor Gap Matrix</h3>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.2rem", marginTop: "1rem" }}>
                {report.gap_analysis.map((gap, gidx) => (
                  <div key={gidx} className="glass-card" style={{ background: "rgba(0,0,0,0.15)", margin: 0, padding: "1rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <h4 style={{ color: "var(--accent-secondary)", fontSize: "0.9rem", margin: 0 }}>{gap.category} Gap</h4>
                      <span className="comp-badge direct" style={{ background: "rgba(239,68,68,0.1)", color: "#f87171", borderColor: "rgba(239,68,68,0.3)", fontSize: "0.7rem", padding: "0.15rem 0.4rem" }}>
                        {gap.priority} Priority
                      </span>
                    </div>
                    <div style={{ fontSize: "0.82rem", marginTop: "0.75rem", display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                      <p><strong>Current State:</strong> {gap.current_state}</p>
                      <p><strong>Competitor State:</strong> {gap.competitor_state}</p>
                      <p><strong>Action:</strong> {gap.recommendation}</p>
                      <p style={{ borderTop: "1px solid rgba(255,255,255,0.05)", paddingTop: "0.4rem", color: "var(--accent-success)", margin: 0 }}>
                        🎯 <strong>Business Impact:</strong> {gap.business_impact} (+{gap.expected_score_improvement} score)
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          <section className="competitors-list">
            <div className="competitors-header">
              <h2>Validated Competitors</h2>
              <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                {report.competitors?.length || 0} competitors analyzed
              </span>
            </div>

            {report.competitors && report.competitors.map((comp, idx) => (
              <div key={idx} className="glass-card competitor-card">
                <div className="comp-header-row">
                  <div className="comp-meta">
                    <h3>{comp.competitor}</h3>
                    <a 
                      href={comp.competitor.startsWith("http") ? comp.competitor : `https://${comp.competitor}`} 
                      className="comp-link" 
                      target="_blank" 
                      rel="noopener noreferrer"
                    >
                      <span>🔗</span> {comp.competitor}
                    </a>
                  </div>
                  <span className="comp-badge direct">direct</span>
                </div>

                <div className="comp-scores-row">
                  <div className="comp-score-item">
                    <span className="comp-score-label">Overall Match</span>
                    <span className="comp-score-val" style={{ color: "var(--accent-primary)" }}>
                      {Math.round(comp.overall_score)}%
                    </span>
                  </div>
                  <div className="comp-score-item">
                    <span className="comp-score-label">Feature Score</span>
                    <span className="comp-score-val">{Math.round(comp.feature_score)}%</span>
                  </div>
                  <div className="comp-score-item">
                    <span className="comp-score-label">Tech Score</span>
                    <span className="comp-score-val">{Math.round(comp.technology_score)}%</span>
                  </div>
                  <div className="comp-score-item">
                    <span className="comp-score-label">SEO Score</span>
                    <span className="comp-score-val">{Math.round(comp.seo_score)}%</span>
                  </div>
                </div>

                <div className="comp-details-grid">
                  <div className="comp-detail-box">
                    <h4>📌 Value Proposition</h4>
                    <p>{comp.value_proposition || "Not disclosed"}</p>
                    <h4 style={{ marginTop: "1rem" }}>👥 Target Audience</h4>
                    <p>{comp.target_audience || "Not disclosed"}</p>
                  </div>
                  <div className="comp-detail-box">
                    <h4>🏷️ Pricing Details</h4>
                    <p><strong>Model:</strong> {comp.pricing_model || "Not disclosed"}</p>
                    <p><strong>Evidence:</strong> {comp.pricing_evidence || "None"}</p>
                  </div>
                </div>

                <div className="comp-details-grid">
                  <div className="comp-detail-box">
                    <h4>✅ Notable Strength</h4>
                    <p style={{ color: "#34d399" }}>{comp.notable_strength || "No significant strengths logged."}</p>
                  </div>
                  <div className="comp-detail-box">
                    <h4>⚠️ Notable Weakness</h4>
                    <p style={{ color: "#f87171" }}>{comp.notable_weakness || "No significant weaknesses logged."}</p>
                  </div>
                </div>

                <div style={{ borderTop: "1px solid rgba(255, 255, 255, 0.05)", paddingTop: "1rem" }}>
                  <h4>Feature Gaps (Target Missing)</h4>
                  <div style={{ marginTop: "0.5rem" }}>
                    {comp.missing_features && comp.missing_features.length > 0 ? (
                      comp.missing_features.map((feat, fidx) => (
                        <span key={fidx} className="badge-tag missing-tag">{feat}</span>
                      ))
                    ) : (
                      <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>No feature gaps identified.</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </section>
        </div>

        <div className="sidebar-column">
          <section className="glass-card">
            <h3 className="sidebar-title">Gaps & Keywords</h3>
            <div>
              <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
                The target site should optimize content for these keywords / topics:
              </p>
              {report.strengths && report.strengths.length > 0 ? (
                report.strengths.map((gap, gidx) => {
                  const text = typeof gap === 'string' ? gap : gap.strength;
                  return <span key={gidx} className="badge-tag">{text}</span>;
                })
              ) : (
                <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>No content gaps detected.</span>
              )}
            </div>
          </section>

          <section className="glass-card">
            <h3 className="sidebar-title">Recommended Actions</h3>
            <div className="sidebar-list">
              {report.recommendations && report.recommendations.map((rec, idx) => {
                const text = typeof rec === 'string' ? rec : `${rec.recommendation} (${rec.issue})`;
                const priority = typeof rec === 'string' ? (idx === 0 ? "high" : idx > 2 ? "low" : "medium") : rec.priority.toLowerCase();
                const impact = typeof rec === 'string' ? "" : rec.impact || rec.business_impact;

                return (
                  <div key={idx} className="recommendation-item">
                    <div className="rec-meta">
                      <span className={`rec-priority ${priority}`}>{priority} priority</span>
                      {impact && <span className="badge-tag" style={{ marginLeft: "0.5rem", fontSize: "0.7rem", padding: "0.1rem 0.3rem" }}>{impact}</span>}
                    </div>
                    <p className="rec-text">{text}</p>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      </div>
    );
  };

  return (
    <div className="app-container">
      {/* Brand Header */}
      <header className="app-header">
        <div className="brand">
          <i data-lucide="shield-alert" className="brand-icon"></i>
          <h1>Website Intelligence Platform</h1>
        </div>
        <div className="connection-status">
          <span className="status-dot"></span>
          <span>FastAPI Online</span>
        </div>
      </header>

      {/* Tabs Navigation */}
      <div className="tabs-navigation">
        <button 
          className={`tab-btn ${activeTab === "orchestrate" ? "active" : ""}`}
          onClick={() => setActiveTab("orchestrate")}
        >
          🚀 Full Orchestrator
        </button>
        <button 
          className={`tab-btn ${activeTab === "discover" ? "active" : ""}`}
          onClick={() => setActiveTab("discover")}
        >
          🔍 Competitor Discovery
        </button>
        <button 
          className={`tab-btn ${activeTab === "crawl" ? "active" : ""}`}
          onClick={() => setActiveTab("crawl")}
        >
          🕷️ Web Crawler
        </button>
        <button 
          className={`tab-btn ${activeTab === "analyze" ? "active" : ""}`}
          onClick={() => setActiveTab("analyze")}
        >
          📊 Site Analyzer
        </button>
      </div>

      {/* ==================== TAB 1: ORCHESTRATE ==================== */}
      {activeTab === "orchestrate" && (
        <div>
          <section className="glass-card">
            <form onSubmit={handleOrchSubmit} className="search-grid">
              <div className="form-group">
                <label>Target Website URL</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={orchUrl}
                  onChange={(e) => setOrchUrl(e.target.value)}
                  placeholder="e.g. https://example.com"
                  disabled={orchLoading}
                  required
                />
              </div>
              
              <div className="form-group">
                <label>Target Location</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={orchLoc}
                  onChange={(e) => setOrchLoc(e.target.value)}
                  placeholder="e.g. Bangalore"
                  disabled={orchLoading}
                />
              </div>

              <div className="form-group">
                <label>Max Crawl Pages</label>
                <input 
                  type="number" 
                  min="1" 
                  max="10" 
                  className="form-input" 
                  value={orchPages}
                  onChange={(e) => setOrchPages(e.target.value)}
                  disabled={orchLoading}
                />
              </div>

              <div className="form-group">
                <label>Max Competitors</label>
                <input 
                  type="number" 
                  min="1" 
                  max="10" 
                  className="form-input" 
                  value={orchResults}
                  onChange={(e) => setOrchResults(e.target.value)}
                  disabled={orchLoading}
                />
              </div>

              <button type="submit" className="btn-primary" disabled={orchLoading}>
                {orchLoading ? (
                  <React.Fragment>
                    <span className="spin">⏳</span> Analyzing...
                  </React.Fragment>
                ) : (
                  <React.Fragment>
                    <span>⚡</span> Run Full Pipeline
                  </React.Fragment>
                )}
              </button>
            </form>
          </section>

          {orchProgress >= 0 && (orchLoading || orchReport) && (
            <section className="glass-card progress-container" style={{ marginTop: "2rem" }}>
              <div className="progress-header">
                <h3>Pipeline Stages</h3>
                <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                  {orchLoading ? "Workflow executing..." : "Workflow completed"}
                </span>
              </div>
              <div className="progress-steps">
                {stages.map((stage, idx) => {
                  let stateClass = "";
                  let icon = idx + 1;
                  
                  if (idx < orchProgress) {
                    stateClass = "completed";
                    icon = "✓";
                  } else if (idx === orchProgress) {
                    stateClass = "active";
                    if (orchLoading) icon = "⚡";
                  }

                  return (
                    <div key={idx} className={`step-item ${stateClass}`}>
                      <div className="step-circle">{icon}</div>
                      <span className="step-title">{stage.title}</span>
                    </div>
                  );
                })}
              </div>
            </section>
          )}

          {orchError && (
            <div className="error-box" style={{ marginTop: "2rem" }}>
              <strong>Orchestration Error: </strong> {orchError}
            </div>
          )}

          {orchReport && renderReportDashboard(orchReport)}
        </div>
      )}

      {/* ==================== TAB 2: COMPETITOR DISCOVERY ==================== */}
      {activeTab === "discover" && (
        <div>
          <section className="glass-card">
            <form onSubmit={handleDiscSubmit} className="search-grid">
              <div className="form-group">
                <label>Company Website URL</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={discUrl}
                  onChange={(e) => setDiscUrl(e.target.value)}
                  disabled={discLoading}
                  required
                />
              </div>

              <div className="form-group">
                <label>Target Location</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={discLoc}
                  onChange={(e) => setDiscLoc(e.target.value)}
                  placeholder="e.g. Bengaluru"
                  disabled={discLoading}
                />
              </div>

              <div className="form-group">
                <label>Max Results</label>
                <input 
                  type="number" 
                  min="1" 
                  max="50" 
                  className="form-input" 
                  value={discResults}
                  onChange={(e) => setDiscResults(e.target.value)}
                  disabled={discLoading}
                />
              </div>

              <div className="form-group">
                <label>Provider Mode</label>
                <select 
                  className="form-input"
                  value={discProvider}
                  onChange={(e) => setDiscProvider(e.target.value)}
                  disabled={discLoading}
                >
                  <option value="hybrid">hybrid (Google + Tavily)</option>
                  <option value="tavily">tavily</option>
                  <option value="google">google</option>
                </select>
              </div>

              <button type="submit" className="btn-primary" disabled={discLoading}>
                {discLoading ? <span className="spin">⏳</span> : "Discover"}
              </button>
            </form>
          </section>

          {discError && <div className="error-box" style={{ marginTop: "2rem" }}>{discError}</div>}

          {discOutput && (
            <div style={{ marginTop: "2rem" }}>
              <div className="competitors-header">
                <h2>Discovered Domains ({discOutput.total}) {discLoc && `in ${discLoc}`}</h2>
                <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                  Search completed in {discOutput.duration_seconds?.toFixed(2)} seconds
                </span>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem", marginTop: "1rem" }}>
                {discOutput.competitors?.map((comp, idx) => (
                  <div key={idx} className="glass-card" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
                      <h3 style={{ fontSize: "1.2rem" }}>{comp.name}</h3>
                      <div style={{ display: "flex", gap: "0.5rem" }}>
                        {comp.location && (
                          <span className="comp-badge" style={{ background: "rgba(16, 185, 129, 0.1)", color: "#34d399", borderColor: "rgba(16, 185, 129, 0.3)", fontSize: "0.7rem", textTransform: "capitalize" }}>
                            📍 {comp.location}
                          </span>
                        )}
                        <span className="comp-badge direct" style={{ background: "rgba(6, 182, 212, 0.1)", color: "#22d3ee", borderColor: "rgba(6, 182, 212, 0.3)" }}>
                          {comp.competitor_type}
                        </span>
                      </div>
                    </div>
                    <a href={comp.domain} target="_blank" className="comp-link" rel="noopener noreferrer">🔗 {comp.domain}</a>
                    <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", lineHeight: "1.5" }}>{comp.description}</p>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "auto", paddingTop: "0.5rem", borderTop: "1px solid rgba(255,255,255,0.05)" }}>
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Discovery Confidence:</span>
                      <strong style={{ color: "var(--accent-success)" }}>{Math.round(comp.confidence * 100)}%</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== TAB 3: WEB CRAWLER ==================== */}
      {activeTab === "crawl" && (
        <div>
          <section className="glass-card">
            <form onSubmit={handleCrawlSubmit} className="search-grid">
              <div className="form-group" style={{ gridColumn: "span 2" }}>
                <label>Website URL to Crawl</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={crawlUrl}
                  onChange={(e) => setCrawlUrl(e.target.value)}
                  disabled={crawlLoading}
                  required
                />
              </div>

              <div className="form-group">
                <label>Max Pages</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={crawlPages}
                  onChange={(e) => setCrawlPages(e.target.value)}
                  disabled={crawlLoading}
                />
              </div>

              <div className="form-group">
                <label>Crawler Provider</label>
                <select 
                  className="form-input"
                  value={crawlProvider}
                  onChange={(e) => setCrawlProvider(e.target.value)}
                  disabled={crawlLoading}
                >
                  <option value="firecrawl">firecrawl</option>
                  <option value="local">local</option>
                </select>
              </div>

              <button type="submit" className="btn-primary" disabled={crawlLoading}>
                {crawlLoading ? <span className="spin">⏳</span> : "Start Crawl"}
              </button>
            </form>

            <div style={{ display: "flex", gap: "2rem", marginTop: "1rem" }}>
              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.85rem", cursor: "pointer" }}>
                <input 
                  type="checkbox" 
                  checked={crawlFollow} 
                  onChange={(e) => setCrawlFollow(e.target.checked)}
                  disabled={crawlLoading}
                />
                Follow internal subpages links
              </label>

              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.85rem", cursor: "pointer" }}>
                <input 
                  type="checkbox" 
                  checked={crawlCache} 
                  onChange={(e) => setCrawlCache(e.target.checked)}
                  disabled={crawlLoading}
                />
                Use cache if available
              </label>
            </div>
          </section>

          {crawlError && <div className="error-box" style={{ marginTop: "2rem" }}>{crawlError}</div>}

          {crawlOutput && (
            <div style={{ marginTop: "2rem" }}>
              <div className="glass-card" style={{ marginBottom: "2rem" }}>
                <h3>Crawl Execution Results</h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1rem", marginTop: "1.5rem" }}>
                  <div className="comp-score-item">
                    <span className="comp-score-label">Root Domain URL</span>
                    <span className="comp-score-val" style={{ fontSize: "1.2rem", color: "var(--accent-secondary)" }}>
                      {crawlOutput.url}
                    </span>
                  </div>
                  <div className="comp-score-item">
                    <span className="comp-score-label">Pages Discovered</span>
                    <span className="comp-score-val" style={{ fontSize: "1.2rem" }}>
                      {crawlOutput.crawl?.pages?.length || 0}
                    </span>
                  </div>
                  <div className="comp-score-item">
                    <span className="comp-score-label">Status</span>
                    <span className="comp-score-val" style={{ fontSize: "1.2rem", color: "var(--accent-success)" }}>
                      Success
                    </span>
                  </div>
                </div>
              </div>

              <h3>Indexed Pages Table</h3>
              <div className="glass-card" style={{ marginTop: "1rem", padding: "1rem", overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left", fontSize: "0.85rem" }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
                      <th style={{ padding: "0.75rem" }}>Page Title</th>
                      <th style={{ padding: "0.75rem" }}>Path URL</th>
                      <th style={{ padding: "0.75rem", width: "100px" }}>Markdown Size</th>
                      <th style={{ padding: "0.75rem", width: "100px" }}>HTML Size</th>
                      <th style={{ padding: "0.75rem", width: "100px" }}>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {crawlOutput.crawl?.pages?.map((page, pidx) => (
                      <React.Fragment key={pidx}>
                        <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}>
                          <td style={{ padding: "0.75rem", color: "var(--text-primary)", fontWeight: "500" }}>
                            {page.title || "No title found"}
                          </td>
                          <td style={{ padding: "0.75rem", color: "var(--text-secondary)" }}>{page.url}</td>
                          <td style={{ padding: "0.75rem" }}>{page.markdown ? `${(page.markdown.length / 1024).toFixed(1)} KB` : "0 KB"}</td>
                          <td style={{ padding: "0.75rem" }}>{page.html ? `${(page.html.length / 1024).toFixed(1)} KB` : "0 KB"}</td>
                          <td style={{ padding: "0.75rem" }}>
                            <button 
                              type="button" 
                              className="tab-btn" 
                              style={{ padding: "0.25rem 0.6rem", fontSize: "0.75rem", margin: 0 }}
                              onClick={() => setExpandedCrawlPage(expandedCrawlPage === pidx ? null : pidx)}
                            >
                              {expandedCrawlPage === pidx ? "Hide" : "Details"}
                            </button>
                          </td>
                        </tr>
                        {expandedCrawlPage === pidx && (
                          <tr style={{ background: "rgba(0, 0, 0, 0.25)" }}>
                            <td colSpan="5" style={{ padding: "1.5rem" }}>
                              <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                                <div>
                                  <h4 style={{ color: "var(--accent-secondary)", fontSize: "0.9rem", marginBottom: "0.25rem" }}>📝 Meta Description</h4>
                                  <p style={{ color: "var(--text-secondary)", fontSize: "0.85rem", lineHeight: "1.4" }}>
                                    {page.description || "No description crawled for this page."}
                                  </p>
                                </div>
                                
                                <div>
                                  <h4 style={{ color: "var(--accent-secondary)", fontSize: "0.9rem", marginBottom: "0.25rem" }}>📄 Raw Text / Markdown Preview</h4>
                                  <pre style={{ 
                                    background: "rgba(10, 15, 26, 0.8)", 
                                    border: "1px solid rgba(255, 255, 255, 0.08)", 
                                    borderRadius: "8px", 
                                    padding: "1rem", 
                                    color: "#cbd5e1", 
                                    fontFamily: "monospace", 
                                    fontSize: "0.8rem", 
                                    maxHeight: "250px", 
                                    overflowY: "auto", 
                                    whiteSpace: "pre-wrap",
                                    margin: 0
                                  }}>
                                    {page.markdown || "No extracted markdown content."}
                                  </pre>
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== TAB 4: TARGET ANALYZER ==================== */}
      {activeTab === "analyze" && (
        <div>
          <section className="glass-card">
            <form onSubmit={handleAnalSubmit} style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
              <div className="search-grid" style={{ gridTemplateColumns: "1fr auto" }}>
                <div className="form-group">
                  <label>Target Site URL to Analyze</label>
                  <input 
                    type="text" 
                    className="form-input" 
                    value={analUrl}
                    onChange={(e) => setAnalUrl(e.target.value)}
                    disabled={analLoading}
                    required
                  />
                </div>

                <button type="submit" className="btn-primary" disabled={analLoading}>
                  {analLoading ? <span className="spin">⏳</span> : "Start Analyzer"}
                </button>
              </div>

              <div className="form-group">
                <label>Competitors Domains/URLs List (One domain per line)</label>
                <textarea 
                  className="form-input" 
                  rows="4" 
                  value={analComps}
                  onChange={(e) => setAnalComps(e.target.value)}
                  disabled={analLoading}
                  placeholder="https://competitor1.com&#10;https://competitor2.com"
                  required
                />
              </div>
            </form>
          </section>

          {analError && <div className="error-box" style={{ marginTop: "2rem" }}>{analError}</div>}

          {analOutput && (
            <div style={{ marginTop: "2rem" }}>
              <div className="glass-card" style={{ borderLeft: "4px solid var(--accent-success)", marginBottom: "2rem" }}>
                <h3 style={{ color: "var(--accent-success)" }}>✔️ Analysis Completed</h3>
                <div style={{ marginTop: "1rem", display: "flex", flexDirection: "column", gap: "0.5rem", fontSize: "0.9rem" }}>
                  <p><strong>Job Status:</strong> {analOutput.status}</p>
                  <p><strong>Job Identifier:</strong> {analOutput.job_id}</p>
                  <p><strong>Message:</strong> {analOutput.message}</p>
                </div>
              </div>

              {analOutput.report && renderReportDashboard(analOutput.report)}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// Render the React application
const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
