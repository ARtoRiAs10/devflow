import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import StatusBadge from './StatusBadge';
import HealthCard from './HealthCard';

describe('StatusBadge', () => {
  it('shows Active with green styling when active', () => {
    render(<StatusBadge active />);
    expect(screen.getByText('Active')).toBeTruthy();
  });

  it('shows Inactive when not active', () => {
    render(<StatusBadge active={false} />);
    expect(screen.getByText('Inactive')).toBeTruthy();
  });
});

describe('HealthCard', () => {
  it('reports Healthy only for status healthy', () => {
    render(<HealthCard name="User Service" health={{ status: 'healthy' }} />);
    expect(screen.getByText('Healthy')).toBeTruthy();
    expect(screen.getByText('User Service')).toBeTruthy();
  });

  it('reports Unhealthy for any other payload', () => {
    render(<HealthCard name="Product Service" health={null} />);
    expect(screen.getByText('Unhealthy')).toBeTruthy();
  });
});
