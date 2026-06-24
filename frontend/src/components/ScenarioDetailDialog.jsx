import { useEffect, useState } from 'react'

import {
  Box, Button, Chip, Dialog, DialogContent, DialogTitle,
  IconButton, Typography,
} from '@mui/material'
import { X, BookOpen, Users, Calendar } from '@phosphor-icons/react'

import { scenariosApi } from '../api/client'

/**
 * 场景模板详情对话框
 *
 * 功能：
 * - 展示场景模板的详细信息
 * - 显示角色列表和事件列表
 * - 支持选择场景模板
 */
export function ScenarioDetailDialog({ open, onClose, templateId, onSelect }) {
  const [template, setTemplate] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!open || !templateId) return

    setLoading(true)
    scenariosApi.getTemplate(templateId)
      .then((res) => {
        setTemplate(res.data)
      })
      .catch((err) => {
        console.error('Failed to load template:', err)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [open, templateId])

  const handleSelect = () => {
    if (template && onSelect) {
      onSelect(template)
    }
    onClose()
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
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
          <BookOpen size={22} weight="bold" style={{ color: 'var(--color-accent)' }} />
          <Typography variant="h6" sx={{ fontWeight: 700 }}>
            {loading ? '加载中...' : template?.name || '场景详情'}
          </Typography>
        </Box>
        <IconButton onClick={onClose}><X size={20} /></IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 3 }}>
        {loading ? (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
              加载中...
            </Typography>
          </Box>
        ) : !template ? (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body2" sx={{ color: 'var(--color-text-muted)' }}>
              无法加载场景详情
            </Typography>
          </Box>
        ) : (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {/* 基本信息 */}
            <Box>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <Typography sx={{ fontSize: 24 }}>{template.icon}</Typography>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>{template.name}</Typography>
              </Box>
              <Typography variant="body2" sx={{ color: 'var(--color-text-secondary)', mb: 1.5 }}>
                {template.description}
              </Typography>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Chip
                  icon={<Users size={14} />}
                  label={`${template.agent_count} 角色`}
                  size="small"
                  sx={{ fontWeight: 600 }}
                />
                <Chip
                  icon={<Calendar size={14} />}
                  label={`${template.total_days} 天`}
                  size="small"
                  sx={{ fontWeight: 600 }}
                />
              </Box>
            </Box>

            {/* 角色列表 */}
            {template.agents && template.agents.length > 0 && (
              <Box>
                <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                  角色列表
                </Typography>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {template.agents.map((agent, index) => (
                    <Box
                      key={index}
                      sx={{
                        p: 1.5,
                        borderRadius: 'var(--radius-md)',
                        border: '1px solid var(--color-border)',
                        bgcolor: 'var(--color-surface-muted)',
                      }}
                    >
                      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                          {agent.name}
                        </Typography>
                        <Chip label={agent.personality || '普通'} size="small" sx={{ height: 20, fontSize: 10 }} />
                      </Box>
                      <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block' }}>
                        {agent.background || '无背景描述'}
                      </Typography>
                    </Box>
                  ))}
                </Box>
              </Box>
            )}

            {/* 事件列表 */}
            {template.events && template.events.length > 0 && (
              <Box>
                <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                  预设事件
                </Typography>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {template.events.map((event, index) => (
                    <Box
                      key={index}
                      sx={{
                        p: 1.5,
                        borderRadius: 'var(--radius-md)',
                        border: '1px solid var(--color-border)',
                        bgcolor: 'var(--color-surface-muted)',
                      }}
                    >
                      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                          {event.title}
                        </Typography>
                        <Chip label={`Day ${event.day}`} size="small" sx={{ height: 20, fontSize: 10 }} />
                      </Box>
                      <Typography variant="caption" sx={{ color: 'var(--color-text-muted)', display: 'block' }}>
                        {event.description || '无描述'}
                      </Typography>
                    </Box>
                  ))}
                </Box>
              </Box>
            )}
          </Box>
        )}
      </DialogContent>

      <Box sx={{
        display: 'flex', gap: 1.5, px: 3, pb: 2,
        borderTop: '1px solid var(--color-border)',
        pt: 2,
      }}>
        <Button
          variant="outlined"
          onClick={onClose}
          sx={{ flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600 }}
        >
          关闭
        </Button>
        {template && (
          <Button
            variant="contained"
            onClick={handleSelect}
            sx={{
              flex: 1, borderRadius: 'var(--radius-md)', textTransform: 'none', fontWeight: 600,
              bgcolor: 'var(--color-accent)', '&:hover': { bgcolor: 'var(--color-accent-hover)' },
            }}
          >
            选择此场景
          </Button>
        )}
      </Box>
    </Dialog>
  )
}