# Incident Investigation Dashboard

A modern React dashboard for real-time monitoring of incident investigations with WebSocket support.

## Features

- 🎨 **Dark Theme with Glassmorphic Design** - Beautiful, modern UI
- 📊 **Real-time Updates** - WebSocket integration for live data
- 🤖 **Agent Monitoring** - Track all agents and their status
- 📈 **Metrics Visualization** - Real-time charts and metrics
- 📝 **Log Streaming** - Filterable log viewer
- ⏱️ **Timeline Visualization** - Interactive event timeline
- 📄 **Report Viewer** - View and download generated reports
- 📱 **Responsive Design** - Works on mobile and desktop
- 🔄 **Auto-reconnect** - Automatic WebSocket reconnection
- 🎯 **Error Boundaries** - Graceful error handling

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Backend API running on `http://localhost:8000`

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

The dashboard will be available at `http://localhost:3000`

### Build

```bash
npm run build
```

## Project Structure

```
frontend/
├── src/
│   ├── components/       # React components
│   │   ├── Header.jsx
│   │   ├── AgentStatusGrid.jsx
│   │   ├── InvestigationControl.jsx
│   │   ├── TimelineVisualization.jsx
│   │   ├── MetricsCharts.jsx
│   │   ├── LogStream.jsx
│   │   ├── ProgressTracker.jsx
│   │   ├── ReportViewer.jsx
│   │   └── ErrorBoundary.jsx
│   ├── hooks/            # Custom React hooks
│   │   ├── useWebSocket.js
│   │   └── useInvestigation.js
│   ├── context/          # React context
│   │   └── InvestigationContext.jsx
│   ├── utils/            # Utility functions
│   ├── App.jsx           # Main app component
│   ├── main.jsx          # Entry point
│   └── index.css         # Global styles
├── index.html
├── package.json
├── vite.config.js
└── tailwind.config.js
```

## Components

### Header
Displays system status, current phase, connection indicator, and theme toggle.

### AgentStatusGrid
Shows all agents with their current status, queue size, and processing metrics.

### InvestigationControl
Form to start new investigations with JSON input. Includes pause/resume/stop controls.

### TimelineVisualization
Interactive timeline of investigation events with filtering and export.

### MetricsCharts
Real-time charts showing system metrics (memory, API calls, cost, CPU).

### LogStream
Scrolling log viewer with search and filtering by agent and severity level.

### ProgressTracker
Visual progress indicator showing current phase and overall progress.

### ReportViewer
Displays generated investigation reports with preview and download.

## WebSocket Integration

The dashboard connects to the backend WebSocket endpoint (`/ws`) and receives:

- `agent_status` - Agent status updates
- `phase_change` - Investigation phase changes
- `metrics_update` - System metrics
- `timeline_event` - Timeline events
- `log_message` - Log messages

Auto-reconnection is handled automatically with exponential backoff.

## Styling

Uses Tailwind CSS with a custom dark theme. The design features:

- Glassmorphic cards with backdrop blur
- Smooth animations and transitions
- Responsive grid layouts
- Custom scrollbar styling

## Development

### Adding New Components

1. Create component in `src/components/`
2. Import and use in `App.jsx`
3. Add any required hooks in `src/hooks/`

### Customizing Theme

Edit `tailwind.config.js` to modify colors, spacing, and other design tokens.

## License

Same as main project.

