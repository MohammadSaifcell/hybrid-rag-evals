import { useEffect, useRef, useState } from "react";
import axios from "axios";
import {
  Activity, Bot, ChevronDown, FileText, FolderOpen, LayoutDashboard,
  LogOut, Menu, MessageSquare, Plus, Search, Send, ShieldCheck,
  Sparkles, Trash2, UploadCloud, X, Clock3, FileCheck2,
  AlertCircle, LoaderCircle, Building2, UserRound, ArrowUpRight
} from "lucide-react";

const api = axios.create({ baseURL: "/api/v1" });

type User = {
  id: number;
  full_name: string;
  email: string;
  is_super_admin: boolean;
};

type Auth = {
  access_token: string;
  user: User;
  organization_id: number;
  organization_name: string;
  role: string;
};

type DocumentItem = {
  id: number;
  filename: string;
  chunks_count: number;
  created_at: string;
};

type Citation = {
  document_name: string;
  page_number: number;
  snippet: string;
  chunk_id: number;
};

type ChatMessage = {
  id: number;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  grounded?: boolean;
  latency?: number;
};

function App() {
  const [auth, setAuth] = useState<Auth | null>(() => {
    const saved = localStorage.getItem("hybrid_auth");
    return saved ? JSON.parse(saved) : null;
  });

  const [page, setPage] = useState("dashboard");
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authLoading, setAuthLoading] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    organization_name: "",
  });

  const fileInput = useRef<HTMLInputElement>(null);
  const chatEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (auth?.access_token) {
      api.defaults.headers.common.Authorization = `Bearer ${auth.access_token}`;
      loadDocuments();
      api.get("/auth/me").catch((err) => {
        if (err.response?.status === 401) logout();
      });
    } else {
      delete api.defaults.headers.common.Authorization;
    }
  }, [auth?.access_token]);

  useEffect(() => {
    chatEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function authenticate(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setAuthLoading(true);

    try {
      let response;

      if (authMode === "login") {
        const body = new URLSearchParams();
        body.append("username", form.email);
        body.append("password", form.password);

        response = await api.post("/auth/login", body, {
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
        });
      } else {
        response = await api.post("/auth/register", form);
      }

      const data: Auth = response.data;
      localStorage.setItem("hybrid_auth", JSON.stringify(data));
      setAuth(data);
      setPage("dashboard");
      setMessages([]);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Authentication failed. Please try again.");
    } finally {
      setAuthLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("hybrid_auth");
    delete api.defaults.headers.common.Authorization;
    setAuth(null);
    setDocuments([]);
    setMessages([]);
    setPage("dashboard");
    setError("");
  }

  async function loadDocuments() {
    try {
      const response = await api.get("/documents", {
        params: { search: search || undefined, page: 1, page_size: 100 },
      });
      setDocuments(response.data.documents || []);
      setTotal(response.data.total || 0);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Unable to load documents.");
    }
  }

  async function uploadDocument(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a PDF file.");
      e.target.value = "";
      return;
    }

    const body = new FormData();
    body.append("file", file);

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.post("/documents/upload", body);
      setSuccess(
        response.data.status === "already_indexed"
          ? "This document is already indexed."
          : `${file.name} uploaded and indexed successfully.`,
      );
      await loadDocuments();
    } catch (err: any) {
      setError(err.response?.data?.detail || "Document upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }

  async function deleteDocument(document: DocumentItem) {
    if (!window.confirm(`Delete "${document.filename}" and its indexed chunks?`)) return;

    setError("");
    setSuccess("");

    try {
      await api.delete(`/documents/${document.id}`);
      setSuccess("Document deleted successfully.");
      await loadDocuments();
    } catch (err: any) {
      setError(err.response?.data?.detail || "Unable to delete document.");
    }
  }

  async function askQuestion(e: React.FormEvent) {
    e.preventDefault();
    const prompt = question.trim();
    if (prompt.length < 3 || loading) return;

    setQuestion("");
    setError("");
    setMessages((old) => [
      ...old,
      { id: Date.now(), role: "user", content: prompt },
    ]);
    setLoading(true);

    try {
      const response = await api.post("/ask", { question: prompt });
      const data = response.data;

      setMessages((old) => [
        ...old,
        {
          id: Date.now() + 1,
          role: "assistant",
          content: data.answer,
          citations: data.citations || [],
          grounded: data.grounded,
          latency: data.latency_ms,
        },
      ]);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Unable to generate an answer.");
      setMessages((old) => [
        ...old,
        {
          id: Date.now() + 1,
          role: "assistant",
          content: "I couldn't process that question. Please try again.",
          citations: [],
          grounded: false,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function navigate(target: string) {
    setPage(target);
    setMobileOpen(false);
    setError("");
    setSuccess("");
    if (target === "documents") loadDocuments();
  }

  if (!auth) {
    return (
      <div className="auth-screen">
        <div className="auth-decoration auth-decoration-one" />
        <div className="auth-decoration auth-decoration-two" />
        <div className="auth-brand">
          <div className="brand-mark"><Sparkles size={23} /></div>
          <span>Hybrid<span className="brand-light">RAG</span></span>
        </div>

        <div className="auth-card">
          <div className="auth-icon"><ShieldCheck size={25} /></div>
          <p className="eyebrow">DOCUMENT INTELLIGENCE PLATFORM</p>
          <h1>{authMode === "login" ? "Welcome back" : "Create your workspace"}</h1>
          <p className="auth-subtitle">
            {authMode === "login"
              ? "Sign in to continue to your AI workspace."
              : "Get started with secure AI-powered document search."}
          </p>

          {error && <div className="alert alert-error"><AlertCircle size={17} />{error}</div>}

          <form onSubmit={authenticate} className="auth-form">
            {authMode === "register" && (
              <>
                <label>Full name</label>
                <input required minLength={2} placeholder="Your full name"
                  value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                <label>Organization name</label>
                <input required minLength={2} placeholder="Your organization"
                  value={form.organization_name} onChange={(e) => setForm({ ...form, organization_name: e.target.value })} />
              </>
            )}
            <label>Email address</label>
            <input required type="email" placeholder="you@company.com"
              value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <label>Password</label>
            <input required type="password" minLength={8} placeholder="Enter your password"
              value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />

            <button className="primary-button auth-submit" disabled={authLoading}>
              {authLoading ? <LoaderCircle className="spin" size={18} /> :
                authMode === "login" ? "Sign in" : "Create account"}
              {!authLoading && <ArrowUpRight size={18} />}
            </button>
          </form>

          <p className="auth-switch">
            {authMode === "login" ? "Don't have an account?" : "Already have an account?"}
            <button onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setError(""); }}>
              {authMode === "login" ? "Create account" : "Sign in"}
            </button>
          </p>
        </div>
        <p className="auth-footer">Secure workspace · AI-powered document intelligence</p>
      </div>
    );
  }

  const navItems = [
    { id: "dashboard", label: "Overview", icon: LayoutDashboard },
    { id: "documents", label: "Documents", icon: FolderOpen },
    { id: "chat", label: "AI Assistant", icon: MessageSquare },
  ];

  return (
    <div className="app-shell">
      {mobileOpen && <div className="mobile-overlay" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-mark"><Sparkles size={21} /></div>
          <span>Hybrid<span className="brand-light">RAG</span></span>
          <button className="mobile-close" onClick={() => setMobileOpen(false)}><X size={19} /></button>
        </div>

        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-card">
          <div className="workspace-icon"><Building2 size={18} /></div>
          <div className="workspace-info">
            <strong>{auth.organization_name}</strong>
            <span>{auth.role} workspace</span>
          </div>
          <ChevronDown size={15} />
        </div>

        <div className="nav-label">MENU</div>
        <nav className="sidebar-nav">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button key={item.id} onClick={() => navigate(item.id)}
                className={`nav-item ${page === item.id ? "nav-active" : ""}`}>
                <Icon size={19} />
                <span>{item.label}</span>
                {item.id === "documents" && <span className="nav-count">{total}</span>}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="security-card">
            <ShieldCheck size={19} />
            <div><strong>Workspace secured</strong><span>Private organization data</span></div>
          </div>
          <div className="profile-row">
            <div className="avatar">{auth.user.full_name.slice(0, 1).toUpperCase()}</div>
            <div className="profile-info">
              <strong>{auth.user.full_name}</strong>
              <span>{auth.user.email}</span>
            </div>
            <button className="icon-button" title="Sign out" onClick={logout}><LogOut size={17} /></button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobileOpen(true)}><Menu size={21} /></button>
          <div className="breadcrumb">Workspace <span>/</span> <strong>{navItems.find((n) => n.id === page)?.label}</strong></div>
          <div className="topbar-right">
            <span className="online-indicator"><i /> System ready</span>
            <div className="top-avatar">{auth.user.full_name.slice(0, 1).toUpperCase()}</div>
          </div>
        </header>

        <div className="page-content">
          {(error || success) && (
            <div className={`alert ${error ? "alert-error" : "alert-success"}`}>
              {error ? <AlertCircle size={17} /> : <FileCheck2 size={17} />}
              <span>{error || success}</span>
              <button onClick={() => { setError(""); setSuccess(""); }}><X size={16} /></button>
            </div>
          )}

          {page === "dashboard" && (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">YOUR WORKSPACE</p>
                  <h1>Good to see you, {auth.user.full_name.split(" ")[0]}</h1>
                  <p className="muted">Your documents and AI-powered insights, all in one place.</p>
                </div>
                <button className="primary-button" onClick={() => navigate("chat")}><Sparkles size={17} /> Ask AI</button>
              </div>

              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-icon stat-purple"><FolderOpen size={21} /></div>
                  <span>Total documents</span>
                  <strong>{total}</strong>
                  <small>In your workspace</small>
                </div>
                <div className="stat-card">
                  <div className="stat-icon stat-blue"><FileCheck2 size={21} /></div>
                  <span>Indexed documents</span>
                  <strong>{documents.length}</strong>
                  <small>Available for AI search</small>
                </div>
                <div className="stat-card">
                  <div className="stat-icon stat-green"><Activity size={21} /></div>
                  <span>Workspace status</span>
                  <strong className="status-text">Active</strong>
                  <small>Connected to your API</small>
                </div>
              </div>

              <div className="dashboard-grid">
                <section className="panel recent-panel">
                  <div className="panel-heading">
                    <div><h2>Recent documents</h2><p>Your latest indexed files</p></div>
                    <button className="text-button" onClick={() => navigate("documents")}>View all <ArrowUpRight size={15} /></button>
                  </div>
                  {documents.length === 0 ? (
                    <EmptyState icon={<FolderOpen size={25} />} title="No documents yet" text="Upload a PDF to start asking questions." />
                  ) : documents.slice(0, 5).map((doc) => (
                    <div className="document-row" key={doc.id}>
                      <div className="file-icon"><FileText size={20} /></div>
                      <div className="document-info"><strong>{doc.filename}</strong><span>{doc.chunks_count} indexed chunks</span></div>
                      <span className="file-status"><i /> Indexed</span>
                    </div>
                  ))}
                </section>

                <section className="panel quick-panel">
                  <div className="quick-icon"><Sparkles size={24} /></div>
                  <p className="eyebrow">AI POWERED SEARCH</p>
                  <h2>Find answers in your documents</h2>
                  <p className="muted">Ask natural-language questions and get grounded answers with source citations.</p>
                  <button className="primary-button full-button" onClick={() => navigate("chat")}>Start a conversation <ArrowUpRight size={17} /></button>
                </section>
              </div>

              <section className="upload-banner">
                <div className="upload-banner-icon"><UploadCloud size={25} /></div>
                <div><h3>Bring your knowledge into one place</h3><p>Upload PDF documents to make them searchable with AI.</p></div>
                <button className="secondary-button" onClick={() => fileInput.current?.click()} disabled={uploading}>
                  <Plus size={17} /> Upload PDF
                </button>
              </section>
            </>
          )}

          {page === "documents" && (
            <>
              <div className="page-heading">
                <div><p className="eyebrow">KNOWLEDGE BASE</p><h1>Documents</h1><p className="muted">Manage and search your indexed PDF documents.</p></div>
                <button className="primary-button" onClick={() => fileInput.current?.click()} disabled={uploading}>
                  {uploading ? <LoaderCircle className="spin" size={17} /> : <UploadCloud size={17} />}
                  {uploading ? "Uploading..." : "Upload document"}
                </button>
              </div>

              <div className="toolbar">
                <div className="search-box"><Search size={18} /><input placeholder="Search documents..." value={search} onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === "Enter" && loadDocuments()} /><button onClick={loadDocuments}>Search</button></div>
                <span className="results-count">{total} documents</span>
              </div>

              <section className="panel table-panel">
                <div className="table-header"><span>DOCUMENT</span><span>CHUNKS</span><span>UPLOADED</span><span>STATUS</span><span>ACTIONS</span></div>
                {documents.length === 0 ? (
                  <EmptyState icon={<FolderOpen size={25} />} title="No matching documents" text="Upload a PDF or change your search." />
                ) : documents.map((doc) => (
                  <div className="table-row" key={doc.id}>
                    <div className="table-file"><div className="file-icon"><FileText size={19} /></div><strong>{doc.filename}</strong></div>
                    <span>{doc.chunks_count}</span>
                    <span>{new Date(doc.created_at).toLocaleDateString()}</span>
                    <span><span className="file-status"><i /> Indexed</span></span>
                    <button className="icon-button danger-button" title="Delete document" disabled={auth.role !== "admin"} onClick={() => deleteDocument(doc)}><Trash2 size={17} /></button>
                  </div>
                ))}
              </section>
              {auth.role !== "admin" && <p className="muted permission-note">Only organization admins can delete documents.</p>}
            </>
          )}

          {page === "chat" && (
            <div className="chat-layout">
              <div className="chat-heading">
                <div><p className="eyebrow">YOUR AI ASSISTANT</p><h1>Ask your documents</h1><p className="muted">Answers are generated using your organization's indexed documents.</p></div>
                <div className="ai-status"><span /> AI ready</div>
              </div>

              <div className="chat-window">
                {messages.length === 0 ? (
                  <div className="chat-welcome">
                    <div className="welcome-orb"><Bot size={34} /></div>
                    <p className="eyebrow">HYBRID RETRIEVAL + AI</p>
                    <h2>What would you like to know?</h2>
                    <p className="muted">Ask a question about the content in your uploaded documents.</p>
                    <div className="suggestion-grid">
                      {["Summarize my uploaded documents", "What are the key points?", "Find important dates and details"].map((s) => (
                        <button key={s} onClick={() => setQuestion(s)}><MessageSquare size={16} />{s}<ArrowUpRight size={14} /></button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="message-list">
                    {messages.map((message) => (
                      <div className={`message ${message.role}`} key={message.id}>
                        <div className="message-avatar">{message.role === "assistant" ? <Sparkles size={17} /> : <UserRound size={17} />}</div>
                        <div className="message-body">
                          <div className="message-author">{message.role === "assistant" ? "Hybrid AI" : "You"}</div>
                          <div className="message-text">{message.content}</div>
                          {message.role === "assistant" && (
                            <div className="answer-meta">
                              <span className={message.grounded ? "grounded" : "not-grounded"}>{message.grounded ? "Grounded answer" : "Insufficient source context"}</span>
                              {message.latency !== undefined && <span><Clock3 size={13} /> {message.latency.toFixed(0)} ms</span>}
                            </div>
                          )}
                          {!!message.citations?.length && (
                            <div className="citations">
                              <strong><FileCheck2 size={15} /> Sources ({message.citations.length})</strong>
                              {message.citations.map((citation) => (
                                <div className="citation-card" key={citation.chunk_id}>
                                  <div><FileText size={15} /><b>{citation.document_name}</b><span>Page {citation.page_number}</span></div>
                                  <p>{citation.snippet}</p>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                    {loading && <div className="message assistant"><div className="message-avatar"><Sparkles size={17} /></div><div className="message-body"><div className="message-author">Hybrid AI</div><div className="typing"><i /><i /><i /> <span>Searching your documents...</span></div></div></div>}
                    <div ref={chatEnd} />
                  </div>
                )}
              </div>

              <form className="chat-composer" onSubmit={askQuestion}>
                <textarea rows={2} value={question} onChange={(e) => setQuestion(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); askQuestion(e); } }} placeholder="Ask a question about your documents..." />
                <div className="composer-bottom"><span><ShieldCheck size={14} /> Responses grounded in indexed sources</span><button className="send-button" type="submit" disabled={loading || question.trim().length < 3}>{loading ? <LoaderCircle className="spin" size={18} /> : <Send size={18} />} Ask AI</button></div>
              </form>
            </div>
          )}
        </div>
      </main>

      <input ref={fileInput} type="file" accept=".pdf,application/pdf" hidden onChange={uploadDocument} />
    </div>
  );
}

function EmptyState({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return <div className="empty-state"><div>{icon}</div><strong>{title}</strong><p>{text}</p></div>;
}

export default App;
