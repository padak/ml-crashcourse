# Event Scout Frontend

React + TypeScript + Vite frontend for Event Scout application.

## Setup

Install dependencies:

```bash
npm install
```

## Development

Start the development server:

```bash
npm run dev
```

The frontend will be available at http://localhost:5173

## Build

Build for production:

```bash
npm run build
```

## Tech Stack

- **React 18** - UI library
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **React Router** - Client-side routing
- **TanStack Query** - Server state management
- **Tailwind CSS** - Styling

## Project Structure

```
src/
├── api/          # API client and HTTP calls
├── components/   # Reusable React components
├── hooks/        # Custom React hooks
├── pages/        # Page components
├── types/        # TypeScript type definitions
├── App.tsx       # Main app component with routing
├── main.tsx      # Entry point
└── index.css     # Global styles
```

## API Configuration

The frontend proxies API requests to the backend server at `http://localhost:8000`. This is configured in `vite.config.ts`:

```typescript
server: {
  proxy: {
    '/api': 'http://localhost:8000'
  }
}
```

Make sure the backend server is running before starting the frontend.
