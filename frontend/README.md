# Research Report Workstation - Frontend

React + TypeScript frontend for the Research Report Workstation application.

## Setup

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Copy `.env.example` to `.env` (or create `.env`):
```bash
VITE_API_URL=http://localhost:8000
```

### Running the Application

Development mode:
```bash
npm run dev
```

Build for production:
```bash
npm run build
```

Preview production build:
```bash
npm run preview
```

The application will be available at http://localhost:5173

## Project Structure

```
frontend/
├── src/
│   ├── components/      # React components
│   ├── pages/           # Page components
│   ├── hooks/           # Custom React hooks
│   ├── services/        # API services
│   ├── types/           # TypeScript type definitions
│   ├── App.tsx          # Main app component
│   ├── main.tsx         # Entry point
│   └── index.css        # Global styles
├── public/              # Static assets
├── index.html           # HTML template
├── vite.config.ts       # Vite configuration
├── tailwind.config.js   # Tailwind CSS configuration
└── package.json
```

## Features

- **Search & Filter**: Global search with multi-dimensional filters
- **PDF Viewer**: Embedded PDF viewer with translation toggle
- **AI Chat**: Context-aware AI assistant for report analysis
- **Batch Import**: Bulk import PDFs from folders
- **Responsive Design**: Works on desktop and tablet devices

## Technologies

- React 18
- TypeScript
- Tailwind CSS
- React Query (TanStack Query)
- React Router
- Axios
- React PDF
- Lucide Icons
