# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react/README.md) uses [Babel](https://babeljs.io/) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

## Authentication API configuration

The frontend sends authentication requests to `/api/v1`. For local development,
set `VITE_API_BASE_URL` to the backend origin (origin only, without `/api/v1`).
The Vite development server proxies `/api` requests to that origin, keeping
browser requests same-origin and avoiding a local cross-origin request.

For example, set the value in an untracked local `.env.local` file after
confirming the backend's actual origin:

```text
VITE_API_BASE_URL=<backend-origin>
```

Do not put credentials, JWT signing keys, or other secrets in `VITE_` variables.
For production, configure the web server or gateway to proxy `/api` to the
backend, or configure the backend's CORS policy for the deployed frontend origin.
