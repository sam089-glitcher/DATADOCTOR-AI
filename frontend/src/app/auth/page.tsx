'use client';

import React, { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Activity, ArrowRight, Lock, Mail, User } from 'lucide-react';
import { api, setSignedIn } from '@/lib/api';
import { AccountControls } from '@/components/AccountControls';
import { useWorkspace } from '@/context/workspace-context';
import { Alert, Button, Card, Input, Label } from '@/components/ui/primitives';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

const registerSchema = z.object({
  full_name: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

type LoginValues = z.infer<typeof loginSchema>;
type RegisterValues = z.infer<typeof registerSchema>;

function AuthFormInner() {
  const router = useRouter();
  const params = useSearchParams();
  const initialMode = params.get('mode') === 'register' ? 'register' : 'login';
  const [mode, setMode] = useState<'login' | 'register'>(initialMode);
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { user, refreshUser } = useWorkspace();

  useEffect(() => {
    if (user) {
      router.replace('/dashboard');
    }
  }, [user, router]);

  const loginForm = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });
  const registerForm = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const handleLogin = async (values: LoginValues) => {
    setServerError('');
    setSubmitting(true);
    try {
      await api.login(values);
      setSignedIn(true);
      await refreshUser();
      router.push('/dashboard');
    } catch (e) {
      setServerError(e instanceof Error ? e.message : 'Login failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (values: RegisterValues) => {
    setServerError('');
    setSubmitting(true);
    try {
      await api.register(values);
      setSignedIn(true);
      await refreshUser();
      router.push('/dashboard');
    } catch (e) {
      setServerError(e instanceof Error ? e.message : 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-10">
      <Link href="/" className="mb-8 flex items-center gap-2.5">
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-obsidian text-limeAccent">
          <Activity className="h-5 w-5" />
        </div>
        <div>
          <div className="font-display text-lg font-bold tracking-tight text-ink">
            DataDoctor <span className="rounded-md bg-limeAccent px-1.5 py-0.5 text-xs text-obsidian">AI</span>
          </div>
          <div className="text-[11px] font-medium text-muted">Private Data Science Workspace</div>
        </div>
      </Link>

      <Card className="w-full max-w-md p-6 md:p-8">
        <div className="mb-6 grid grid-cols-2 rounded-full border border-[#DFDFD8] bg-canvas p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setServerError('');
            }}
            className={`rounded-full py-2 text-xs font-bold transition ${
              mode === 'login' ? 'bg-obsidian text-white shadow-sm' : 'text-muted hover:text-ink'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setServerError('');
            }}
            className={`rounded-full py-2 text-xs font-bold transition ${
              mode === 'register' ? 'bg-obsidian text-white shadow-sm' : 'text-muted hover:text-ink'
            }`}
          >
            Create Account
          </button>
        </div>

        {serverError && (
          <Alert tone="danger" className="mb-4">
            {serverError}
          </Alert>
        )}

        {mode === 'login' ? (
          <form onSubmit={loginForm.handleSubmit(handleLogin)} className="space-y-4">
            <div>
              <Label htmlFor="login-email">Email Address</Label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                <Input id="login-email" type="email" placeholder="analyst@company.com" className="pl-10" {...loginForm.register('email')} />
              </div>
              {loginForm.formState.errors.email && (
                <p className="mt-1 text-xs text-red-600">{loginForm.formState.errors.email.message}</p>
              )}
            </div>
            <div>
              <Label htmlFor="login-password">Password</Label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                <Input id="login-password" type="password" placeholder="••••••••" className="pl-10" {...loginForm.register('password')} />
              </div>
              {loginForm.formState.errors.password && (
                <p className="mt-1 text-xs text-red-600">{loginForm.formState.errors.password.message}</p>
              )}
            </div>
            <Button type="submit" variant="lime" disabled={submitting} className="w-full" size="lg">
              {submitting ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>
        ) : (
          <form onSubmit={registerForm.handleSubmit(handleRegister)} className="space-y-4">
            <div>
              <Label htmlFor="reg-name">Full Name</Label>
              <div className="relative">
                <User className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                <Input id="reg-name" placeholder="Dr. Ada Lovelace" className="pl-10" {...registerForm.register('full_name')} />
              </div>
              {registerForm.formState.errors.full_name && (
                <p className="mt-1 text-xs text-red-600">{registerForm.formState.errors.full_name.message}</p>
              )}
            </div>
            <div>
              <Label htmlFor="reg-email">Email Address</Label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                <Input id="reg-email" type="email" placeholder="analyst@company.com" className="pl-10" {...registerForm.register('email')} />
              </div>
              {registerForm.formState.errors.email && (
                <p className="mt-1 text-xs text-red-600">{registerForm.formState.errors.email.message}</p>
              )}
            </div>
            <div>
              <Label htmlFor="reg-password">Password (min 8 chars)</Label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                <Input id="reg-password" type="password" placeholder="Create strong password" className="pl-10" {...registerForm.register('password')} />
              </div>
              {registerForm.formState.errors.password && (
                <p className="mt-1 text-xs text-red-600">{registerForm.formState.errors.password.message}</p>
              )}
            </div>
            <Button type="submit" variant="lime" disabled={submitting} className="w-full" size="lg">
              {submitting ? 'Creating account...' : 'Create Workspace Account'}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>
        )}
        {mode === 'login' && <AccountControls recovery/>}
      </Card>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-canvas" />}>
      <AuthFormInner />
    </Suspense>
  );
}
