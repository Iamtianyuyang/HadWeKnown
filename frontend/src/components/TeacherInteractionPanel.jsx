import { useEffect, useState } from 'react'

import {
  Box, Button, Chip, Dialog, DialogContent, DialogTitle,
  IconButton, List, ListItem, ListItemText, TextField, Typography,
} from '@mui/material'
import { X, Chats, Plus, Trash, User } from '@phosphor-icons/react'

import { simulationApi } from '../api/client'

/**
 * 教师互动面板组件
 *
 * 功能：
 * - 查看教师互动事件历史
 * - 创建新的教师互动事件
 * - 支持多种互动类型（鼓励、提醒、辅导、批评）
 */
export function TeacherInteractionPanel({ open, onClose }) {
  const [interactions, setInteractions] = useState([])
  const [loading, setLoading] = useState(false)
  const [newInteraction, setNewInteraction] = useState({
    scope: 'class',          // class 全班 / individual 指定学生
    teacher_role: '班主任',
    target_agent_id: '',
    message: '',
  })

  const fetchInteractions = async () => {
    setLoading(true)
    try {
      // 后端返回 {events: [...]}
      const res = await simulationApi.getTeacherInteractions()
      setInteractions(res.data?.events || [])
    } catch (err) {
      console.error('Failed to fetch interactions:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open) {
      fetchInteractions()
    }
  }, [open])

  // 后端载荷: {scope, teacher_role, target_agent_ids: [], message}
  const handleCreateInteraction = async () => {
    if (!newInteraction.message) return
    if (newInteraction.scope === 'individual' && !newInteraction.target_agent_id) return

    try {
      await simulationApi.createTeacherInteraction({
        scope: newInteraction.scope,
        teacher_role: newInteraction.teacher_role,
        target_agent_ids: newInteraction.scope === 'individual'
          ? [newInteraction.target_agent_id]
          : [],
        message: newInteraction.message,
      })
      setNewInteraction((prev) => ({ ...prev, message: '', target_agent_id: '' }))
      fetchInteractions()
    } catch (err) {
      console.error('Failed to create interaction:', err)
    }
  }

  const interactionTypes = [
    { value: 'encourage', label: '鼓励', color: 'var(--color-success)' },
    { value: 'remind', label: '提醒', color: 'var(--color-warning)' },
    { value: 'tutor', label: '辅导', color: 'var(--color-info)' },
    { value: 'criticize', label: '批评', color: 'var(--color-danger)' },
  ]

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
          <Chats size={22} weight="bold" style={{ color: 'var(--color-accent)' }} />
          <Typography variant="h6" sx={{ fontWeight: 700 }}>教师互动</Typography>
        </Box>
        <IconButton onClick={onClose}><X size={20} /></IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 2 }}>
        {/* 创建新互动 */}
        <Box sx={{
          p: 2,
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--color-border)',
          bgcolor: 'var(--color-surface-muted)',
          mb: 2,
        }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>
            创建新互动
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            <Box sx={{ display: 'flex', gap: 0.5 }}>
              {[
                { value: 'class', label: '全班' },
                { value: 'individual', label: '指定学生' },
              ].map((opt) => (
                <Chip
                  key={opt.value}
                  label={opt.label}
                  size="small"
                  onClick={() => setNewInteraction((prev) => ({ ...prev, scope: opt.value }))}
                  sx={{
                    cursor: 'pointer',
                    bgcolor: newInteraction.scope === opt.value
                      ? 'var(--color-accent)'
                      : 'var(--color-surface)',
                    color: newInteraction.scope === opt.value
                      ? '#fff'
                      : 'var(--color-text-muted)',
                    fontWeight: 600,
                  }}
                />
              ))}
            </Box>
            <TextField
              size="small"
              label="教师角色"
              value={newInteraction.teacher_role}
              onChange={(e) => setNewInteraction((prev) => ({ ...prev, teacher_role: e.target.value }))}
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
            />
            {newInteraction.scope === 'individual' && (
              <TextField
                size="small"
                label="目标学生ID"
                placeholder="如 agent_001"
                value={newInteraction.target_agent_id}
                onChange={(e) => setNewInteraction((prev) => ({ ...prev, target_agent_id: e.target.value }))}
                sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
              />
            )}
            <TextField
              size="small"
              label="互动内容"
              placeholder="输入互动消息..."
              multiline
              rows={2}
              value={newInteraction.message}
              onChange={(e) => setNewInteraction(prev => ({ ...prev, message: e.target.value }))}
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: 'var(--radius-md)' } }}
            />
            <Button
              variant="contained"
              disabled={!newInteraction.message || (newInteraction.scope === 'individual' && !newInteraction.target_agent_id)}
              onClick={handleCreateInteraction}
              sx={{
                borderRadius: 'var(--radius-md)',
                textTransform: 'none',
                fontWeight: 600,
                bgcolor: 'var(--color-accent)',
                '&:hover': { bgcolor: 'var(--color-accent-hover)' },
              }}
            >
              发送互动
            </Button>
          </Box>
        </Box>

        {/* 互动历史 */}
        <Box>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
            互动历史
          </Typography>
          {loading ? (
            <Box sx={{ textAlign: 'center', py: 2 }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
                加载中...
              </Typography>
            </Box>
          ) : interactions.length === 0 ? (
            <Box sx={{ textAlign: 'center', py: 2 }}>
              <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
                暂无互动记录
              </Typography>
            </Box>
          ) : (
            <List sx={{ p: 0, maxHeight: 300, overflow: 'auto' }}>
              {interactions.map((interaction, index) => (
                <ListItem
                  key={interaction.id || index}
                  sx={{
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--color-border)',
                    mb: 1,
                    bgcolor: 'var(--color-surface)',
                  }}
                >
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                        <Chip
                          size="small"
                          icon={<User size={12} />}
                          label={interaction.teacher_role || '老师'}
                          sx={{ height: 20, fontSize: 10 }}
                        />
                        <Chip
                          size="small"
                          label={interaction.scope === 'class' ? '全班' : `学生 ${(interaction.target_agent_ids || []).join(',')}`}
                          sx={{
                            height: 20,
                            fontSize: 10,
                            bgcolor: 'var(--color-accent-light)',
                            color: 'var(--color-accent)',
                          }}
                        />
                        <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', ml: 'auto' }}>
                          Day {interaction.day ?? '-'} T-{interaction.timeline ?? '-'}
                        </Typography>
                      </Box>
                    }
                    secondary={
                      <Typography variant="body2" sx={{ color: 'var(--color-text-secondary)' }}>
                        {interaction.message}
                      </Typography>
                    }
                  />
                </ListItem>
              ))}
            </List>
          )}
        </Box>
      </DialogContent>

      <Box sx={{
        display: 'flex', gap: 1.5, px: 3, pb: 2,
        borderTop: '1px solid var(--color-border)',
        pt: 2,
      }}>
        <Button
          variant="outlined"
          onClick={fetchInteractions}
          sx={{ flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          刷新列表
        </Button>
      </Box>
    </Dialog>
  )
}