import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import LandingPage from '../page';

vi.mock('@/lib/api', () => ({ apiFetch: vi.fn().mockResolvedValue({}) }));

describe('LandingPage', () => {
  it('renders DataDoctor AI engines and value propositions', () => {
    render(<LandingPage />);
    expect(screen.getByText(/Your AI-Powered Data Scientist/i)).toBeInTheDocument();
    expect(screen.getByText(/Safe Ingestion & Explorer/i)).toBeInTheDocument();
    expect(screen.getByText(/Transparent Health Profiling/i)).toBeInTheDocument();
    expect(screen.getByText(/ML Bias & Variance Lab/i)).toBeInTheDocument();
  });
});
