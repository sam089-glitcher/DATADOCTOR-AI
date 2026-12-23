import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { AccountControls } from '../AccountControls';
import { PlanList } from '../PlanList';
import { apiFetch } from '@/lib/api';

vi.mock('@/lib/api', () => ({apiFetch: vi.fn()}));
const request = vi.mocked(apiFetch);

describe('account options and plans', () => {
  beforeEach(() => request.mockReset());

  it('shows loading and retries an unavailable plan catalog', async () => {
    request.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({
      starter: {price: 999, storage_mb: 250, training_jobs: 0, monitors: 0, teams: false, rules: false},
    });
    render(<PlanList/>);
    expect(screen.getByRole('status')).toHaveTextContent('Loading plans');
    expect(await screen.findByRole('alert')).toHaveTextContent('Prices unavailable');
    fireEvent.click(screen.getByRole('button', {name:'Retry'}));
    expect(await screen.findByText('₹999')).toBeVisible();
    expect(screen.queryByText('Custom rules')).toBeNull();
  });

  it('renders the trial period and yearly quote from the plan catalog', async () => {
    request.mockResolvedValueOnce({
      trial: {price:0,trial_days:9,storage_mb:75,datasets:5,teams:true,members:3,workspaces:2},
      starter: {price:999,annual_price:9990,storage_mb:250,datasets:50}
    });
    render(<PlanList/>);
    expect(await screen.findByText('9 days')).toBeVisible();
    expect(screen.getByText('₹9,990 / year')).toBeVisible();
    expect(screen.getByText('3 seats · 2 workspaces')).toBeVisible();
  });

  it('requests a code without claiming mail delivery and surfaces rejection', async () => {
    request.mockResolvedValueOnce({email:true}).mockResolvedValueOnce({accepted:true})
      .mockRejectedValueOnce(new Error('Invalid or expired code.'));
    render(<AccountControls recovery/>);
    fireEvent.click(await screen.findByText('Forgot password?'));
    fireEvent.change(screen.getByLabelText('Recovery email'), {target:{value:'test@example.com'}});
    fireEvent.click(screen.getByText('Request code'));
    expect(await screen.findByRole('status')).toHaveTextContent('If the address is registered');
    fireEvent.change(screen.getByLabelText('Email code'), {target:{value:'x'.repeat(40)}});
    fireEvent.change(screen.getByLabelText('New password'), {target:{value:'example123'}});
    fireEvent.click(screen.getByText('Reset password'));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired code');
  });
});
