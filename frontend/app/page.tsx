'use client';

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  ShieldAlert,
  ShieldCheck,
  FileText,
  Upload,
  Globe,
  MessageSquare,
  Mic,
  AlertTriangle,
  RefreshCw,
  Trash2,
  XCircle,
  Loader2,
  Activity,
  Layers,
  Sparkles
} from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export default function SOCDashboard() {
  const [activeTab, setActiveTab] = useState<'url' | 'text' | 'screenshot' | 'audio'>('url');
  const [inputValue, setInputValue] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await axios.get(`${API_BASE}/scans?limit=10`);
      setHistory(Array.isArray(res.data) ? res.data : []);
    } catch (err: any) {
      console.warn('Scan history unavailable:', err.message);
    } finally {
      setHistoryLoading(false);
    }
  };

  const clearHistory = async () => {
    if (!window.confirm('Delete all scan history? This cannot be undone.')) return;
    try {
      await axios.delete(`${API_BASE}/scans`);
      await fetchHistory();
    } catch (err: any) {
      setError(`Could not clear scan history: ${err.response?.data?.detail || err.message}`);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleTabChange = (tab: 'url' | 'text' | 'screenshot' | 'audio') => {
    setActiveTab(tab);
    setInputValue('');
    setSelectedFile(null);
    setError('');
  };

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    // Pre-flight validation
    if (activeTab === 'url' && (!inputValue || !inputValue.trim())) {
      setError('Please provide a target URL to scan.');
      return;
    }
    if (activeTab === 'text' && (!inputValue || !inputValue.trim())) {
      setError('Please paste suspicious text or SMS content to analyze.');
      return;
    }
    if ((activeTab === 'screenshot' || activeTab === 'audio') && !selectedFile) {
      setError(`Please select a valid ${activeTab === 'screenshot' ? 'image' : 'audio'} file.`);
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      let res;
      if (activeTab === 'url') {
        res = await axios.post(`${API_BASE}/scan/url`, { url: inputValue.trim() });
      } else if (activeTab === 'text') {
        res = await axios.post(`${API_BASE}/scan/text`, { text: inputValue.trim() });
      } else if (activeTab === 'screenshot' && selectedFile) {
        const formData = new FormData();
        formData.append('file', selectedFile);
        res = await axios.post(`${API_BASE}/scan/screenshot`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      } else if (activeTab === 'audio' && selectedFile) {
        const formData = new FormData();
        formData.append('file', selectedFile);
        res = await axios.post(`${API_BASE}/scan/audio`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      }

      if (res && res.data) {
        setResult(res.data);
        fetchHistory();
      }
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      if (typeof detail === 'string') {
        setError(detail);
      } else if (Array.isArray(detail)) {
        setError(detail.map((d: any) => d.msg || JSON.stringify(d)).join(', '));
      } else if (err.message) {
        setError(`Connection Error: ${err.message}. Ensure backend is running at ${API_BASE}.`);
      } else {
        setError('Threat vector scan failed. Please check inputs and try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const downloadPDFReport = async (scanData: any) => {
    if (!scanData) return;
    setPdfLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/report/pdf`, scanData, {
        responseType: 'blob',
      });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `phishguard_report_${scanData.id || 'scan'}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(downloadUrl);
    } catch (err: any) {
      alert('Failed to generate PDF audit report. Please ensure the backend is available.');
    } finally {
      setPdfLoading(false);
    }
  };

  const renderRiskBadge = (risk: string) => {
    const r = (risk || 'UNKNOWN').toUpperCase();
    if (r === 'HIGH') {
      return (
        <span className="px-3 py-1 rounded-full text-xs font-bold font-mono bg-red-950 text-red-400 border border-red-800 shadow-sm">
          RISK: HIGH
        </span>
      );
    }
    if (r === 'MEDIUM') {
      return (
        <span className="px-3 py-1 rounded-full text-xs font-bold font-mono bg-amber-950 text-amber-400 border border-amber-800 shadow-sm">
          RISK: MEDIUM
        </span>
      );
    }
    return (
      <span className="px-3 py-1 rounded-full text-xs font-bold font-mono bg-emerald-950 text-emerald-400 border border-emerald-800 shadow-sm">
        RISK: LOW
      </span>
    );
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-4 sm:p-6 lg:p-8 font-sans selection:bg-cyan-500 selection:text-black">
      {/* Top SOC Navigation Bar */}
      <header className="max-w-7xl mx-auto mb-8 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-800 pb-5">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-cyan-950/80 border border-cyan-800/80 rounded-xl shadow-lg shadow-cyan-950/40">
            <ShieldAlert className="w-7 h-7 text-cyan-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              PhishGuard <span className="text-cyan-400 font-mono text-xs uppercase px-2 py-0.5 rounded bg-cyan-950 border border-cyan-800">SOC Console</span>
            </h1>
            <p className="text-xs text-slate-400">Multi-Modal Threat Detection & Explainable AI Pipeline</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1.5 text-xs bg-slate-900 text-slate-300 border border-slate-800 px-3 py-1 rounded-full font-mono">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            Engines Online
          </span>
          <span className="text-xs bg-cyan-950 text-cyan-400 border border-cyan-800 px-3 py-1 rounded-full font-mono">
            v1.0.0
          </span>
        </div>
      </header>

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Column: Input Console (5 cols) */}
        <div className="lg:col-span-5 bg-slate-900/90 border border-slate-800/80 backdrop-blur rounded-2xl p-6 shadow-2xl space-y-6">
          <div>
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Upload className="w-5 h-5 text-cyan-400" /> Threat Vector Scan
            </h2>
            <p className="text-xs text-slate-400 mt-1">Select a vector modality to initiate multi-stage behavioral analysis.</p>
          </div>

          {/* Modality Tabs */}
          <div className="grid grid-cols-4 gap-1.5 bg-slate-950 p-1.5 rounded-xl border border-slate-800/80">
            {(['url', 'text', 'screenshot', 'audio'] as const).map((tab) => {
              const icons = {
                url: <Globe className="w-3.5 h-3.5" />,
                text: <MessageSquare className="w-3.5 h-3.5" />,
                screenshot: <Upload className="w-3.5 h-3.5" />,
                audio: <Mic className="w-3.5 h-3.5" />,
              };
              return (
                <button
                  key={tab}
                  type="button"
                  onClick={() => handleTabChange(tab)}
                  className={`flex items-center justify-center gap-1.5 py-2 px-2 text-xs font-semibold rounded-lg uppercase tracking-wider transition-all duration-150 ${
                    activeTab === tab
                      ? 'bg-cyan-600 text-white shadow-md shadow-cyan-950'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
                  }`}
                >
                  {icons[tab]}
                  <span className="hidden sm:inline">{tab}</span>
                </button>
              );
            })}
          </div>

          {/* Form */}
          <form onSubmit={handleScan} className="space-y-4">
            {activeTab === 'url' && (
              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">Target Web URL</label>
                <div className="relative">
                  <Globe className="w-4 h-4 absolute left-3 top-3.5 text-slate-500" />
                  <input
                    type="text"
                    required
                    placeholder="https://paypal-security-update.com/login"
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    disabled={loading}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-sm text-slate-100 placeholder-slate-600 focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 transition-all disabled:opacity-50"
                  />
                </div>
                <p className="text-[11px] text-slate-500">Extracts 15 structural features (lengths, tokens, shorteners) for Random Forest scoring.</p>
              </div>
            )}

            {activeTab === 'text' && (
              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">SMS / Message Content</label>
                <div className="relative">
                  <MessageSquare className="w-4 h-4 absolute left-3 top-3.5 text-slate-500" />
                  <textarea
                    required
                    rows={4}
                    placeholder="URGENT: Your account has been temporarily locked due to suspicious activity. Verify credentials at: http://..."
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    disabled={loading}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-sm text-slate-100 placeholder-slate-600 focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 resize-none transition-all disabled:opacity-50"
                  />
                </div>
                <p className="text-[11px] text-slate-500">TF-IDF vectorizer extracts suspicious token coefficients and phishing heuristics.</p>
              </div>
            )}

            {activeTab === 'screenshot' && (
              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">
                  Target Page Screenshot (.png, .jpg, .webp)
                </label>
                <div className="border-2 border-dashed border-slate-800 rounded-xl p-4 bg-slate-950 hover:border-slate-700 transition-all text-center">
                  <input
                    key="screenshot-input"
                    type="file"
                    required
                    accept="image/*"
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    disabled={loading}
                    className="w-full text-xs text-slate-400 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyan-950 file:text-cyan-400 hover:file:bg-cyan-900 cursor-pointer"
                  />
                </div>
                <p className="text-[11px] text-slate-500">MobileNetV2 deep neural network inspects visual layout and brand spoofing cues.</p>
              </div>
            )}

            {activeTab === 'audio' && (
              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">
                  Suspicious Audio Recording (.wav, .mp3, .m4a, .ogg)
                </label>
                <div className="border-2 border-dashed border-slate-800 rounded-xl p-4 bg-slate-950 hover:border-slate-700 transition-all text-center">
                  <input
                    key="audio-input"
                    type="file"
                    required
                    accept="audio/*"
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    disabled={loading}
                    className="w-full text-xs text-slate-400 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyan-950 file:text-cyan-400 hover:file:bg-cyan-900 cursor-pointer"
                  />
                </div>
                <p className="text-[11px] text-slate-500">Whisper transcribes speech into text before phishing classifier heuristic analysis.</p>
              </div>
            )}

            {/* Error Message Alert */}
            {error && (
              <div className="flex items-start gap-2.5 text-xs text-red-300 bg-red-950/60 border border-red-900/80 p-3 rounded-xl animate-fade-in">
                <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="font-semibold text-red-200">Execution Error</p>
                  <p className="text-red-300/90">{error}</p>
                </div>
                <button
                  type="button"
                  onClick={() => setError('')}
                  className="text-red-400 hover:text-red-200"
                >
                  <XCircle className="w-4 h-4" />
                </button>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-cyan-600 hover:bg-cyan-500 active:bg-cyan-700 text-white font-semibold py-3 px-4 rounded-xl text-sm transition-all shadow-lg shadow-cyan-950 flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Analyzing Vector...</span>
                </>
              ) : (
                <>
                  <Activity className="w-4 h-4" />
                  <span>Execute Threat Scan</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Right Column: Results & History (7 cols) */}
        <div className="lg:col-span-7 space-y-6">
          
          {/* Active Scan Result Box */}
          {result ? (
            <div className={`border rounded-2xl p-6 shadow-2xl bg-slate-900/90 transition-all ${
              result.verdict === 'Phishing'
                ? 'border-red-900/80 shadow-red-950/20'
                : 'border-emerald-900/80 shadow-emerald-950/20'
            }`}>
              {/* Result Header */}
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 mb-6">
                <div className="flex items-center gap-3">
                  {result.verdict === 'Phishing' ? (
                    <div className="p-2.5 bg-red-950/80 border border-red-800 rounded-xl">
                      <AlertTriangle className="w-7 h-7 text-red-500" />
                    </div>
                  ) : (
                    <div className="p-2.5 bg-emerald-950/80 border border-emerald-800 rounded-xl">
                      <ShieldCheck className="w-7 h-7 text-emerald-400" />
                    </div>
                  )}
                  <div>
                    <h2 className="text-xl font-bold text-white flex items-center gap-2">
                      {result.verdict} Detected
                    </h2>
                    <p className="text-xs text-slate-400 font-mono">
                      Vector: <span className="text-cyan-400 font-semibold">{result.scan_type}</span> | Engine: {result.model_version}
                    </p>
                  </div>
                </div>

                <div>{renderRiskBadge(result.risk_level)}</div>
              </div>

              {/* Target Snippet */}
              <div className="mb-4 bg-slate-950/80 border border-slate-800/80 rounded-xl p-3 text-xs font-mono text-slate-300 break-all">
                <span className="text-slate-500 block text-[10px] uppercase font-semibold mb-0.5">Scanned Target</span>
                {result.input_value}
              </div>

              {/* Metrics Grid */}
              <div className="grid grid-cols-2 gap-4 mb-6 bg-slate-950 p-4 rounded-xl border border-slate-800">
                <div>
                  <span className="text-xs text-slate-500 block mb-1">Phishing Probability</span>
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-mono font-bold text-white">
                      {(Number(result.phishing_probability || 0) * 100).toFixed(2)}%
                    </span>
                    <span className="text-xs text-slate-500 font-mono">
                      ({Number(result.phishing_probability || 0).toFixed(4)})
                    </span>
                  </div>
                </div>
                <div>
                  <span className="text-xs text-slate-500 block mb-1">Confidence Score</span>
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-mono font-bold text-white">
                      {Number(result.confidence || 0).toFixed(2)}%
                    </span>
                    <span className="text-xs text-slate-500 font-mono">calibrated</span>
                  </div>
                </div>
              </div>

              {/* Deep Telemetry Breakdown: Audio Transcript */}
              {result.features?.transcript && (
                <div className="mb-6 bg-slate-950 p-4 rounded-xl border border-slate-800">
                  <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-cyan-400 uppercase tracking-wider">
                    <Mic className="w-3.5 h-3.5" /> OpenAI Whisper Audio Transcript
                  </div>
                  <p className="text-xs text-slate-200 italic bg-slate-900/80 p-3 rounded-lg border border-slate-800/60 leading-relaxed">
                    &ldquo;{result.features.transcript}&rdquo;
                  </p>
                </div>
              )}

              {/* Deep Telemetry Breakdown: Explanations & SHAP */}
              {result.explanation && Object.keys(result.explanation).length > 0 && (
                <div className="mb-6 bg-slate-950 p-4 rounded-xl border border-slate-800">
                  <div className="flex items-center gap-2 mb-3 text-xs font-semibold text-cyan-400 uppercase tracking-wider">
                    <Sparkles className="w-3.5 h-3.5" /> Model Explainability & Key Attributions
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {Object.entries(result.explanation).slice(0, 6).map(([key, val]: any) => (
                      <div key={key} className="bg-slate-900 p-2 rounded-lg border border-slate-800/80 text-xs">
                        <span className="text-[10px] text-slate-400 block truncate font-mono">{key.replace('_', ' ')}</span>
                        <span className={`font-mono font-bold ${Number(val) > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                          {typeof val === 'number' ? (val > 0 ? `+${val.toFixed(4)}` : val.toFixed(4)) : String(val)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-2 border-t border-slate-800/60">
                <button
                  type="button"
                  onClick={() => downloadPDFReport(result)}
                  disabled={pdfLoading}
                  className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 active:bg-slate-900 text-slate-200 px-4 py-2.5 rounded-xl text-xs font-semibold border border-slate-700 transition-all cursor-pointer disabled:opacity-50"
                >
                  {pdfLoading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                      <span>Generating PDF Report...</span>
                    </>
                  ) : (
                    <>
                      <FileText className="w-4 h-4 text-cyan-400" />
                      <span>Download Audit Report (PDF)</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          ) : (
            <div className="border border-dashed border-slate-800 rounded-2xl p-12 text-center text-slate-500 bg-slate-900/40">
              <Layers className="w-10 h-10 mx-auto text-slate-700 mb-3" />
              <p className="text-sm font-medium text-slate-400">No active scan telemetry</p>
              <p className="text-xs text-slate-600 mt-1">
                Select a threat vector on the left and click &ldquo;Execute Threat Scan&rdquo; to analyze indicators.
              </p>
            </div>
          )}

          {/* Recent Scan History Feed */}
          <div className="bg-slate-900/90 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
                <Activity className="w-4 h-4 text-cyan-400" /> Recent SOC Feed
              </h3>
              <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={fetchHistory}
                disabled={historyLoading}
                className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition-colors p-1"
                title="Refresh scan history"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${historyLoading ? 'animate-spin text-cyan-400' : ''}`} />
                <span className="text-[11px]">Refresh</span>
              </button>
              <button
                type="button"
                onClick={clearHistory}
                disabled={historyLoading}
                className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition-colors p-1"
                title="Clear scan history"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span className="text-[11px]">Clear</span>
              </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              {history.length === 0 ? (
                <div className="text-center py-8 text-xs text-slate-600 font-mono">
                  No previous scans recorded yet. Execute a scan to populate telemetry.
                </div>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-500 font-mono text-[11px]">
                      <th className="pb-3 font-medium">TYPE</th>
                      <th className="pb-3 font-medium">TARGET VALUE</th>
                      <th className="pb-3 font-medium">VERDICT</th>
                      <th className="pb-3 font-medium">RISK</th>
                      <th className="pb-3 font-medium">TIMESTAMP</th>
                      <th className="pb-3 font-medium text-right">AUDIT</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {history.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 font-mono text-cyan-400 font-semibold">{item.scan_type}</td>
                        <td className="py-3 truncate max-w-[180px] sm:max-w-xs text-slate-300 font-mono" title={item.input_value}>
                          {item.input_value}
                        </td>
                        <td className="py-3">
                          <span className={`font-semibold ${item.verdict === 'Phishing' ? 'text-red-400' : 'text-emerald-400'}`}>
                            {item.verdict}
                          </span>
                        </td>
                        <td className="py-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                            item.risk_level === 'HIGH' ? 'bg-red-950 text-red-400 border border-red-900/60' :
                            item.risk_level === 'MEDIUM' ? 'bg-amber-950 text-amber-400 border border-amber-900/60' :
                            'bg-emerald-950 text-emerald-400 border border-emerald-900/60'
                          }`}>
                            {item.risk_level}
                          </span>
                        </td>
                        <td className="py-3 text-slate-500 font-mono text-[11px]">
                          {item.created_at ? new Date(item.created_at).toLocaleTimeString() : 'N/A'}
                        </td>
                        <td className="py-3 text-right">
                          <button
                            type="button"
                            onClick={() => downloadPDFReport(item)}
                            className="text-slate-400 hover:text-cyan-400 transition-colors p-1"
                            title="Download PDF report"
                          >
                            <FileText className="w-3.5 h-3.5 inline" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>

        </div>

      </div>
    </main>
  );
}
