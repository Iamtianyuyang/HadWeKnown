import { Component } from 'react'
import { Box, Typography } from '@mui/material'

export class ChartErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return (
        <Box sx={{ p: 2, textAlign: 'center', color: '#6b645c' }}>
          <Typography variant="body2">图表加载失败</Typography>
        </Box>
      )
    }
    return this.props.children
  }
}
