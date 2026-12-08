import React from 'react';
import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Activity } from 'lucide-react';
import { Alert, Badge, NoDatasetSelected, StatCard } from '../ui/primitives';

describe('UI primitives', () => {
  it('renders StatCard with label, value, and subtitle', () => {
    render(<StatCard label="Health Score" value="91.5/100" sub="5 indicators" icon={Activity} tone="success" />);
    expect(screen.getByText('Health Score')).toBeInTheDocument();
    expect(screen.getByText('91.5/100')).toBeInTheDocument();
    expect(screen.getByText('5 indicators')).toBeInTheDocument();
  });

  it('renders Alert with title and content', () => {
    render(
      <Alert tone="warning" title="Leakage Guard">
        Resampling runs only in training folds.
      </Alert>
    );
    expect(screen.getByText('Leakage Guard')).toBeInTheDocument();
    expect(screen.getByText('Resampling runs only in training folds.')).toBeInTheDocument();
  });

  it('renders Badge and NoDatasetSelected action', () => {
    render(
      <div>
        <Badge variant="primary">CSV</Badge>
        <NoDatasetSelected />
      </div>
    );
    expect(screen.getByText('CSV')).toBeInTheDocument();
    expect(screen.getByText(/No dataset selected/i)).toBeInTheDocument();
    expect(screen.getByText('Upload Dataset')).toBeInTheDocument();
  });
});
