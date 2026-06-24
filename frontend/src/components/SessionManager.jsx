import { useEffect, useState } from 'react'

import {
  Box, Button, Chip, Dialog, DialogContent, DialogTitle,
  IconButton, List, ListItem, ListItemText, Typography,
} from '@mui/material'
import { X, Clock, Trash, ArrowRight, FolderOpen } from '@phosphor-icons/react'

import { simulationApi } from '../api/client'

/**
 * 会话管理组件
 *
 * 功能：
 * - 列出所有历史会话
 * - 加载会话回放
 * - 删除会话
 * - 创建新会话
 */
export function SessionManager({ open, onClose, onLoadSession }) {
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(false)
  const [selectedSession, setSelectedSession] = useState(null)

  const fetchSessions = async () => {
    setLoading(true)
    try {
      const res = await simulationApi.getSessions()
      setSessions(res.data || [])
    } catch (err) {
      console.error('Failed to fetch sessions:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open) {
      fetchSessions()
    }
  }, [open])

  const handleDeleteSession = async (sessionId) => {
    try {
      await simulationApi.deleteSession(sessionId)
      setSessions((prev) => prev.filter((s) => s.id !== sessionId))
      if (selectedSession?.id === sessionId) {
        setSelectedSession(null)
      }
    } catch (err) {
      console.error('Failed to delete session:', err)
    }
  }

  const handleLoadSession = (session) => {
    if (onLoadSession) {
      onLoadSession(session)
    }
    onClose()
  }

  const formatDate = (dateString) => {
    if (!dateString) return '未知时间'
    const date = new Date(dateString)
    return date.toLocaleString('zh-CN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="sm"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 'var(--radius-xl)',
          bgcolor: 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          maxHeight: '85vh',
        },
      }}
    >
      <DialogTitle sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--color-border)',
        pb: 2,
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <FolderOpen size={22} weight="bold" style={{ color: 'var(--color-accent)' }} />
          <Typography variant="h6" sx={{ fontWeight: 700 }}>会话管理</Typography>
        </Box>
        <IconButton onClick={onClose}><X size={20} /></IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 2 }}>
        {loading ? (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
              加载中...
            </Typography>
          </Box>
        ) : sessions.length === 0 ? (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
              暂无历史会话
            </Typography>
          </Box>
        ) : (
          <List sx={{ p: 0 }}>
            {sessions.map((session) => (
              <ListItem
                key={session.id}
                onClick={() => setSelectedSession(session)}
                sx={{
                  borderRadius: 'var(--radius-md)',
                  border: selectedSession?.id === session.id
                    ? '2px solid var(--color-accent)'
                    : '1px solid var(--color-border)',
                  mb: 1,
                  cursor: 'pointer',
                  bgcolor: selectedSession?.id === session.id
                    ? 'var(--color-accent-light)'
                    : 'transparent',
                  transition: 'all 150ms ease',
                  '&:hover': {
                    borderColor: 'var(--color-accent)',
                    bgcolor: 'var(--color-surface-muted)',
                  },
                }}
              >
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                        {session.name}
                      </Typography>
                      <Chip
                        size="small"
                        icon={<Clock size={12} />}
                        label={formatDate(session.created_at)}
                        sx={{ height: 20, fontSize: 10 }}
                      />
                    </Box>
                  }
                  secondary={
                    <Typography variant="caption" sx={{ color: 'var(--color-text-muted)' }}>
                      {session.description || '无描述'}
                    </Typography>
                  }
                />
                <Box sx={{ display: 'flex', gap: 0.5 }}>
                  <IconButton
                    size="small"
                    onClick={(e) => {
                      e.stopPropagation()
                      handleLoadSession(session)
                    }}
                    sx={{ color: 'var(--color-accent)' }}
                  >
                    <ArrowRight size={16} />
                  </IconButton>
                  <IconButton
                    size="small"
                    onClick={(e) => {
                      e.stopPropagation()
                      handleDeleteSession(session.id)
                    }}
                    sx={{ color: 'var(--color-danger)' }}
                  >
                    <Trash size={16} />
                  </IconButton>
                </Box>
              </ListItem>
            ))}
          </List>
        )}
      </DialogContent>

      <Box sx={{
        display: 'flex', gap: 1.5, px: 3, pb: 2,
        borderTop: '1px solid var(--color-border)',
        pt: 2,
      }}>
        <Button
          variant="outlined"
          onClick={fetchSessions}
          sx={{ flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          刷新列表
        </Button>
        {selectedSession && (
          <Button
            variant="contained"
            onClick={() => handleLoadSession(selectedSession)}
            sx={{
              flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600,
              bgcolor: 'var(--color-accent)', '&:hover': { bgcolor: 'var(--color-accent-hover)' },
            }}
          >
            加载选中会话
          </Button>
        )}
      </Box>
    </Dialog>
  )
}