import { render, screen } from '@testing-library/react';
import App from './App';

afterEach(() => vi.restoreAllMocks());

it('shows version and products from the API', async () => {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => ({
    ok: true,
    json: async () => (url === '/api/health' ? { version: '7' } : [{ id: 1, name: 'Gold Ring', price: 125000 }]),
  }));

  render(<App />);

  expect(await screen.findByText('Gold Ring')).toBeInTheDocument();
  expect(await screen.findByText('Version 7')).toBeInTheDocument();
  expect(screen.getByText('₹1,25,000')).toBeInTheDocument();
});

it('shows an error when the API fails', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: false, status: 500 });
  render(<App />);
  expect(await screen.findByText(/HTTP 500/)).toBeInTheDocument();
});
