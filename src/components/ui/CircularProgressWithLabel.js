import React from 'react';
import { Box, CircularProgress, Typography } from '@mui/material';

function resolveColorSx(color) {
  if (color === 'primary') return 'primary.main';
  if (color === 'secondary') return 'secondary.main';
  if (color === 'inherit') return 'inherit';
  return color; // hex or css color string
}

function CircularProgressWithLabel({ value, label, color = 'primary', size = 80 }) {
  const displayLabel = typeof label === 'string' && label.length > 0
    ? label
    : `${Math.round(Number.isFinite(value) ? value : 0)}%`;
  return (
    <Box sx={{ position: 'relative', display: 'inline-flex' }}>
      <CircularProgress
        variant="determinate"
        value={value}
        color="inherit"
        sx={{ color: resolveColorSx(color) }}
        size={size}
        thickness={5}
      />
      <Box
        sx={{
          top: 0,
          left: 0,
          bottom: 0,
          right: 0,
          position: 'absolute',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Typography
          variant="body2"
          component="div"
          color="text.primary"
          sx={{ fontWeight: 700, fontSize: '0.8rem' }}
        >
          {displayLabel}
        </Typography>
      </Box>
    </Box>
  );
}

export default CircularProgressWithLabel; 