import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ToastRegion } from '@plaidlabs/ui';
import '@plaidlabs/ui/style.css';
import './styles/index.css';
import App from './App';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
      <ToastRegion />
    </BrowserRouter>
  </StrictMode>,
);
