import React, { useState, useEffect, useMemo } from 'react';
import {
  Container,
  Typography,
  Box,
  CircularProgress,
  Alert,
  Snackbar,
  Grid,
  Stack,
  Card,
  CardHeader,
  CardContent,
  Avatar,
  LinearProgress,
  Chip,
  Button
} from '@mui/material';
import InsightsIcon from '@mui/icons-material/Insights';
import HistoryIcon from '@mui/icons-material/History';
import FaceRetouchingNaturalIcon from '@mui/icons-material/FaceRetouchingNatural';
import RecordVoiceOverIcon from '@mui/icons-material/RecordVoiceOver';
import PsychologyIcon from '@mui/icons-material/Psychology';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

function HistoryPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'error',
  });
  const [visibleCount, setVisibleCount] = useState(10);
  const [older, setOlder] = useState([]);
  const [loadingMore, setLoadingMore] = useState(false);

  useEffect(() => {
    const fetchReport = async () => {
      try {
        // Fetch user-specific all-time history
        const response = await fetch('http://localhost:5000/api/history', {
          method: 'GET',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
        });
        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.error || "Failed to fetch history");
        }
        
        // Process the history data to match the expected format
        const today = new Date();
        today.setUTCHours(0, 0, 0, 0);
        const todayStartMs = today.getTime();
        
        const historyData = data || [];
        const todaysRequests = historyData.filter(item => {
          try {
            return new Date(item.timestamp).getTime() >= todayStartMs;
          } catch {
            return false;
          }
        });
        
        // Aggregate today's requests
        const by_service = {};
        const recent = [];
        
        todaysRequests.forEach(req => {
          by_service[req.service_type] = (by_service[req.service_type] || 0) + 1;
          recent.push({
            id: req.id,
            service_type: req.service_type,
            timestamp: req.timestamp,
            preview: (req.result_data || '').slice(0, 160)
          });
        });
        
        const service_breakdown = Object.keys(by_service).map(k => ({
          service_type: k,
          count: by_service[k]
        })).sort((a, b) => a.service_type.localeCompare(b.service_type));
        
        setReport({
          total_requests_today: todaysRequests.length,
          service_breakdown: service_breakdown,
          recent_requests: recent
        });
      } catch (error) {
        console.error("Error fetching history:", error);
        setSnackbar({ open: true, message: error.message || 'Failed to load history.', severity: 'error' });
      } finally {
        setLoading(false);
      }
    };
    fetchReport();
  }, []);

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  const serviceMeta = {
    'face-detection': { label: 'Face Detection', icon: <FaceRetouchingNaturalIcon />, color: '#1976d2' },
    'text-to-speech': { label: 'Text to Speech', icon: <RecordVoiceOverIcon />, color: '#9c27b0' },
    'emotion-detection': { label: 'Emotion Detection', icon: <PsychologyIcon />, color: '#2e7d32' }
  };

  const prettyService = (service) => serviceMeta[service]?.label || (service || '').replace('-', ' ').replace(/\b\w/g, c => c.toUpperCase());

  const relativeTime = (iso) => {
    try {
      const then = new Date(iso);
      const now = new Date();
      const diff = Math.floor((now - then) / 1000);
      if (diff < 60) return `${diff}s ago`;
      const m = Math.floor(diff / 60);
      if (m < 60) return `${m}m ago`;
      const h = Math.floor(m / 60);
      if (h < 24) return `${h}h ago`;
      const d = Math.floor(h / 24);
      return `${d}d ago`;
    } catch {
      return new Date(iso).toLocaleString();
    }
  };

  const renderStatCard = (title, value, icon, color) => (
    <Card sx={{ p: 1 }}>
      <CardHeader
        avatar={<Avatar sx={{ bgcolor: color }}>{icon}</Avatar>}
        title={<Typography variant="subtitle2" color="text.secondary">{title}</Typography>}
      />
      <CardContent sx={{ pt: 0 }}>
        <Typography variant="h4" sx={{ fontWeight: 700 }}>{value}</Typography>
      </CardContent>
    </Card>
  );

  const maxCount = useMemo(() => {
    const items = report?.service_breakdown || [];
    return items.length ? Math.max(...items.map(s => s.count)) : 1;
  }, [report]);

  const todayItems = useMemo(() => report?.recent_requests || [], [report]);
  const combinedItems = useMemo(() => [...todayItems, ...older], [todayItems, older]);
  const totalAvailable = combinedItems.length;

  const loadMore = async () => {
    // If we still have unseen today items, just increase visibleCount
    if (visibleCount < todayItems.length) {
      setVisibleCount(c => c + 10);
      return;
    }
    // Otherwise fetch older once (idempotent if already fetched some)
    if (loadingMore) return;
    setLoadingMore(true);
    try {
      const resp = await fetch('http://localhost:5000/api/history', {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || 'Failed to fetch history');
      
      // Build older list: exclude items that are already in todayItems by id
      const todayIds = new Set(todayItems.map(i => i.id));
      const olderMapped = (data || [])
        .filter(it => !todayIds.has(it.id))
        .sort((a,b) => new Date(b.timestamp) - new Date(a.timestamp))
        .map(it => ({
          id: it.id,
          service_type: it.service_type,
          timestamp: it.timestamp,
          preview: (it.result_data || '').slice(0, 200)
        }));
      setOlder(prev => prev.length ? [...prev, ...olderMapped.slice(0, 50)] : olderMapped.slice(0, 50));
      setVisibleCount(c => c + 10);
    } catch (e) {
      console.error('Error loading older history:', e);
      setSnackbar({ open: true, message: e.message || 'Failed to load more.', severity: 'error' });
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <Container maxWidth="md" sx={{ py: 8, minHeight: '90vh' }}>
      <MotionBox
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        sx={{
          p: 4,
          borderRadius: 4,
          boxShadow: 6,
          background: 'linear-gradient(135deg, rgba(200, 220, 255, 0.5) 0%, rgba(200, 220, 255, 0.3) 100%)',
          textAlign: 'center',
        }}
      >
        <Stack direction="row" spacing={1} justifyContent="center" alignItems="center">
          <HistoryIcon color="primary" />
          <Typography variant="h4" component="h1" gutterBottom sx={{ fontWeight: 700 }}>
            Today’s Activity
          </Typography>
        </Stack>

        <Stack direction="row" spacing={1} justifyContent="center" sx={{ mt: 1, mb: 2 }}>
          <Button
            variant="outlined"
            component="a"
            href="http://localhost:5000/reports/today"
            target="_blank"
            rel="noopener noreferrer"
          >
            Open Today’s Report
          </Button>
          <Button variant="text" onClick={() => window.location.reload()}>Refresh</Button>
        </Stack>

        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
            <CircularProgress />
          </Box>
        ) : !report ? (
          <Typography variant="body1" color="text.secondary" sx={{ mt: 4 }}>
            No activity found for today.
          </Typography>
        ) : (
          <Box>
            {/* Today summary */}
            <Box sx={{ mb: 4 }}>
              <Stack direction="row" spacing={1} justifyContent="center" alignItems="center" sx={{ mb: 2 }}>
                <InsightsIcon color="secondary" />
                <Typography variant="h5" sx={{ fontWeight: 700 }}>Today’s Summary</Typography>
              </Stack>
              <Grid container spacing={2}>
                <Grid item xs={12} sm={6}>
                  {renderStatCard('Total Today', report.total_requests_today, <HistoryIcon />, '#1976d2')}
                </Grid>
                <Grid item xs={12} sm={6}>
                  {renderStatCard('Unique Services', (report.service_breakdown || []).length, <InsightsIcon />, '#2e7d32')}
                </Grid>
              </Grid>
            </Box>

            {/* By Service */}
            <Grid container spacing={2} sx={{ mb: 2 }}>
              <Grid item xs={12}>
                <Card>
                  <CardHeader title={<Typography variant="subtitle2" color="text.secondary">By Service</Typography>} />
                  <CardContent>
                    <Stack spacing={1}>
                      {(report.service_breakdown || []).length === 0 && (
                        <Typography variant="body2" color="text.secondary">No activity yet today.</Typography>
                      )}
                      {(report.service_breakdown || [])
                        .slice()
                        .sort((a, b) => b.count - a.count)
                        .map(s => {
                          const meta = serviceMeta[s.service_type] || {};
                          const pct = maxCount ? Math.round((s.count / maxCount) * 100) : 0;
                          return (
                            <Box key={s.service_type}>
                              <Stack direction="row" justifyContent="space-between">
                                <Stack direction="row" spacing={1} alignItems="center">
                                  <Avatar sx={{ width: 24, height: 24, bgcolor: meta.color || 'primary.main' }}>
                                    {serviceMeta[s.service_type]?.icon || <HistoryIcon fontSize="small" />}
                                  </Avatar>
                                  <Typography variant="body2">{prettyService(s.service_type)}</Typography>
                                </Stack>
                                <Typography variant="body2">{s.count}</Typography>
                              </Stack>
                              <LinearProgress variant="determinate" value={pct} sx={{ height: 8, borderRadius: 1, mt: 0.5 }} />
                            </Box>
                          );
                        })}
                    </Stack>
                  </CardContent>
                </Card>
              </Grid>
            </Grid>

            {/* Recent (redacted) */}
            <Grid container spacing={2}>
              {combinedItems.slice(0, visibleCount).map((item) => {
                const meta = serviceMeta[item.service_type] || {};
                return (
                  <Grid item xs={12} key={`${item.service_type}-${item.id}`}>
                    <Card>
                      <CardHeader
                        avatar={<Avatar sx={{ bgcolor: meta.color || 'primary.main' }}>{meta.icon || <HistoryIcon />}</Avatar>}
                        title={<Typography variant="subtitle1" sx={{ fontWeight: 600 }}>{prettyService(item.service_type)}</Typography>}
                        subheader={`${relativeTime(item.timestamp)} • ${new Date(item.timestamp).toLocaleString()}`}
                        action={<Chip size="small" label={`#${item.id}`} />}
                      />
                      <CardContent sx={{ pt: 0 }}>
                        <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                          {item.preview || 'No additional details available.'}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Grid>
                );
              })}
              {combinedItems.length === 0 && (
                <Grid item xs={12}>
                  <Typography variant="body2" color="text.secondary">Nothing yet today.</Typography>
                </Grid>
              )}
            </Grid>
            {combinedItems.length > visibleCount && (
              <Box sx={{ display: 'flex', justifyContent: 'center', mt: 2 }}>
                <Button variant="contained" onClick={loadMore} disabled={loadingMore}>
                  {loadingMore ? 'Loading…' : 'More'}
                </Button>
              </Box>
            )}
          </Box>
        )}

        <Snackbar
          open={snackbar.open}
          autoHideDuration={6000}
          onClose={handleCloseSnackbar}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
        >
          <Alert onClose={handleCloseSnackbar} severity={snackbar.severity}>
            {snackbar.message}
          </Alert>
        </Snackbar>
      </MotionBox>
    </Container>
  );
}

export default HistoryPage; 