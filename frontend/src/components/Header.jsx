import { Wifi, WifiOff, Moon, Sun, RefreshCw } from 'lucide-react'
import { format } from 'date-fns'

export default function Header({ phase, connected, onReconnect, theme, onToggleTheme }) {
  return (
    <header className="glass border-b border-dark-border sticky top-0 z-50">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-2xl font-bold text-gradient">
              🔍 Incident Investigation Dashboard
            </h1>
            <div className="flex items-center gap-2">
              {connected ? (
                <Wifi className="w-5 h-5 text-dark-success" />
              ) : (
                <WifiOff className="w-5 h-5 text-dark-error animate-pulse" />
              )}
              <span className={`text-sm ${connected ? 'text-dark-success' : 'text-dark-error'}`}>
                {connected ? 'Connected' : 'Disconnected'}
              </span>
              {!connected && (
                <button
                  onClick={onReconnect}
                  className="btn-secondary text-xs p-1"
                  title="Reconnect"
                >
                  <RefreshCw className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <div className="text-sm text-dark-textMuted">Current Phase</div>
              <div className="font-semibold text-dark-accent">{phase}</div>
            </div>
            <div className="text-right">
              <div className="text-sm text-dark-textMuted">Time</div>
              <div className="text-sm">{format(new Date(), 'HH:mm:ss')}</div>
            </div>
            <button
              onClick={onToggleTheme}
              className="btn-secondary p-2"
              title="Toggle theme"
            >
              {theme === 'dark' ? (
                <Sun className="w-5 h-5" />
              ) : (
                <Moon className="w-5 h-5" />
              )}
            </button>
          </div>
        </div>
      </div>
    </header>
  )
}

