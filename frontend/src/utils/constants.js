export const WS_RECONNECT_DELAY = 1000
export const WS_MAX_RECONNECT_DELAY = 30000
export const MAX_LOG_ENTRIES = 500
export const MAX_TIMELINE_EVENTS = 100
export const METRICS_HISTORY_SIZE = 20

export const PHASES = [
  'INITIALIZING',
  'COLLECTING',
  'ANALYZING',
  'LEARNING',
  'DOCUMENTING',
  'COMPLETE',
]

export const LOG_LEVELS = {
  INFO: 'info',
  WARNING: 'warning',
  ERROR: 'error',
}

export const AGENT_STATUS = {
  RUNNING: 'running',
  STOPPED: 'stopped',
  ERROR: 'error',
  STARTING: 'starting',
}

