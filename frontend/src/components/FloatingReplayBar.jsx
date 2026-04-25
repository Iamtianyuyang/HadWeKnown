import { useCallback } from 'react'

import { Box, IconButton, Slider, Typography } from '@mui/material'

import PlayArrowIcon from '@mui/icons-material/PlayArrow'
import PauseIcon from '@mui/icons-material/Pause'
import FastForwardIcon from '@mui/icons-material/FastForward'

import { useMode } from '../hooks/useMode'

export function FloatingReplayBar({
  status,
  replayCache,
  onGoLive,
  reviewDay,
  setReviewDay,
  availableDays,
  isLive,
}) {
  const { isProfessional } = useMode()
  const timeline = String(status?.timeline || 'A').toUpperCase()
  const liveDay = Number(status?.current_day || 0)

  const handleSliderChange = useCallback((_, value) => {
    if (value >= liveDay) {
      onGoLive()
    } else {
      setReviewDay(value)
    }
  }, [liveDay, onGoLive, setReviewDay])

  const show = status?.status === 'running' || status?.status === 'paused' || status?.status === 'done_a' || status?.status === 'done'

  if (!show) return null

  return (
    <Box
      sx={{
        position: 'fixed',
        bottom: 0,
        left: 0,
        right: 0,
        bgcolor: isLive ? '#1a1a1a' : '#2a2a2a',
        color: '#fff',
        px: 3,
        py: 1.5,
        display: 'flex',
        alignItems: 'center',
        gap: 2,
        zIndex: 1300,
        borderTop: '1px solid #333',
      }}
    >
      {!isLive && (
        <Box
          sx={{
            px: 1,
            py: 0.3,
            borderRadius: 1,
            bgcolor: '#d97757',
            fontSize: 11,
            fontWeight: 700,
          }}
        >
          回顾中
        </Box>
      )}

      <Box sx={{ minWidth: 100 }}>
        <Typography variant="body2" sx={{ fontWeight: 600 }}>
          {timeline} · Day {isLive ? liveDay : reviewDay}
        </Typography>
        <Typography variant="caption" sx={{ color: '#aaa' }}>
          {isLive ? '实时' : `回顾第 ${reviewDay} 天`}
        </Typography>
      </Box>

      <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
        <Slider
          value={isLive ? liveDay : reviewDay}
          min={availableDays.length ? Math.min(...availableDays) : 1}
          max={liveDay}
          onChange={handleSliderChange}
          sx={{
            color: '#d97757',
            '& .MuiSlider-thumb': { width: 16, height: 16 },
          }}
        />
      </Box>

      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
        <IconButton size="small" sx={{ color: '#fff' }} onClick={() => {}}>
          <PlayArrowIcon fontSize="small" />
        </IconButton>
        <IconButton size="small" sx={{ color: '#fff' }} onClick={() => {}}>
          <PauseIcon fontSize="small" />
        </IconButton>
        <IconButton size="small" sx={{ color: '#fff' }} onClick={() => {}}>
          <FastForwardIcon fontSize="small" />
        </IconButton>
      </Box>

      {isProfessional && (
        <select
          value="normal"
          onChange={() => {}}
          style={{ background: '#333', color: '#fff', border: '1px solid #555', borderRadius: 4, padding: '4px 8px' }}
        >
          <option value="normal">1x</option>
          <option value="fast">2x</option>
          <option value="max">4x</option>
        </select>
      )}

      <Box
        sx={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          bgcolor: isLive ? '#5b8a72' : '#b98538',
        }}
      />
    </Box>
  )
}
