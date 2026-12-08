'use client';

import React, { useEffect, useState } from 'react';
import { Bot, Send, ShieldCheck, Sparkles } from 'lucide-react';
import { AppShell } from '@/components/layout/AppShell';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  NoDatasetSelected,
  Select,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

const QUICK_QUESTIONS = [
  'Why is this dataset imbalanced and how should we fix it safely?',
  'Explain the missing values and outliers in my dataset.',
  'Are my trained models overfitting or underfitting?',
  'What statistical or Fairlearn fairness risks were found?',
];

export default function AssistantPage() {
  const { activeDataset } = useWorkspace();
  const [focusArea, setFocusArea] = useState('overall');
  const [question, setQuestion] = useState('');
  const [response, setResponse] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const askAssistant = async (overrideQuestion?: string) => {
    if (!activeDataset) return;
    setBusy(true);
    setError('');
    try {
      const q = overrideQuestion !== undefined ? overrideQuestion : question;
      const res = await api.explainWithAssistant(activeDataset.id, {
        focus_area: focusArea,
        question: q.trim() || undefined,
      });
      setResponse(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Assistant request failed.');
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (activeDataset?.id) {
      askAssistant('');
    }
  }, [activeDataset?.id]);

  return (
    <AppShell
      title="AI Recommendation Assistant"
      subtitle="Plain-English explanations grounded strictly in your verified backend statistics—what is wrong, why, risks & next steps"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <Card className="p-5">
            <div className="grid gap-4 md:grid-cols-[200px_1fr_auto] md:items-end">
              <div>
                <Label htmlFor="ai-focus">Diagnostic Focus</Label>
                <Select id="ai-focus" value={focusArea} onChange={(e) => setFocusArea(e.target.value)}>
                  <option value="overall">Overall Diagnostic Briefing</option>
                  <option value="quality">Data Quality & Profiling</option>
                  <option value="imbalance">Class Imbalance</option>
                  <option value="fairness">Fairness & Bias</option>
                  <option value="diagnostics">ML Bias & Variance</option>
                  <option value="optimization">Optimization & Trade-offs</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="ai-q">Ask a Question About Your Dataset Results</Label>
                <Input
                  id="ai-q"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="e.g., Why is Macro-F1 prioritized over accuracy?"
                />
              </div>
              <Button variant="lime" onClick={() => askAssistant()} disabled={busy}>
                <Send className="h-4 w-4" />
                {busy ? 'Analyzing...' : 'Explain Results'}
              </Button>
            </div>

            <div className="mt-3.5 flex flex-wrap gap-2">
              {QUICK_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => {
                    setQuestion(q);
                    askAssistant(q);
                  }}
                  className="rounded-full border border-[#D8DBD2] bg-canvas px-3 py-1 text-[11px] font-semibold text-ink transition hover:border-obsidian hover:bg-obsidian hover:text-limeAccent"
                >
                  {q}
                </button>
              ))}
            </div>
            {error && (
              <Alert tone="danger" className="mt-4">
                {error}
              </Alert>
            )}
          </Card>

          {response && (
            <div className="space-y-6">
              <div className="rounded-3xl bg-obsidian p-6 text-white shadow-obsidian">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-full bg-limeAccent text-obsidian">
                      <Bot className="h-5 w-5" />
                    </div>
                    <div>
                      <h2 className="font-display text-base font-bold text-white">Verified Diagnostic Summary</h2>
                      <p className="text-[11px] text-slate-300">{response.source_of_truth_notice}</p>
                    </div>
                  </div>
                  <Badge variant="primary">
                    <Sparkles className="h-3 w-3" /> {response.provider}
                  </Badge>
                </div>

                <p className="mt-4 rounded-2xl border border-white/10 bg-white/5 p-4 text-sm leading-relaxed text-slate-100">
                  {response.summary}
                </p>

                {response.llm_narrative && (
                  <div className="mt-4 whitespace-pre-wrap rounded-2xl border border-limeAccent/30 bg-limeAccent/10 p-4 text-xs leading-relaxed text-slate-100">
                    {response.llm_narrative}
                  </div>
                )}
              </div>

              <div className="grid gap-5 lg:grid-cols-2">
                {(response.findings || []).map((f: any, idx: number) => (
                  <Card key={idx}>
                    <CardHeader className="flex flex-row items-center justify-between">
                      <div>
                        <CardTitle>{f.area}</CardTitle>
                        <CardDescription>Grounded structured recommendation</CardDescription>
                      </div>
                      <Badge
                        variant={
                          f.severity === 'high' ? 'danger' : f.severity === 'medium' ? 'warning' : 'primary'
                        }
                      >
                        {f.severity}
                      </Badge>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div>
                        <span className="font-bold text-ink">What is wrong: </span>
                        <span className="text-muted">{f.what_is_wrong}</span>
                      </div>
                      <div>
                        <span className="font-bold text-ink">Why it matters: </span>
                        <span className="text-muted">{f.why_it_matters}</span>
                      </div>
                      <div className="rounded-2xl border border-[#C7E782] bg-[#F5FBE8] p-3.5">
                        <div className="font-bold text-obsidian">Recommended Technique: {f.recommended_technique}</div>
                        <div className="mt-1 text-[#334118]">{f.why_recommended}</div>
                      </div>
                      <div>
                        <span className="font-bold text-amber-800">Risks & Trade-offs: </span>
                        <span className="text-muted">{f.risks}</span>
                      </div>
                      <div className="flex items-start gap-1.5 font-semibold text-emerald-700">
                        <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        <span>
                          <b>How to verify:</b> {f.how_to_verify}
                        </span>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
