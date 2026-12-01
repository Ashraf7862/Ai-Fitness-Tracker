import React, { useEffect, useRef, useState, useCallback } from 'react';
import { API_ORIGIN } from '../services/api';
import { ArrowLeft, Camera, Square, Loader2, AlertCircle, Activity } from 'lucide-react';

const LiveWorkoutSession = ({ exercise, onBack, onSessionComplete }) => {
  const videoRef = useRef(null);
  const overlayRef = useRef(null);
  const captureCanvasRef = useRef(null);
  const streamRef = useRef(null);
  const wsRef = useRef(null);
  const intervalRef = useRef(null);
  const inFlightRef = useRef(false);
  const stoppingRef = useRef(false);
  const connectionsRef = useRef([]);
  const sessionIdRef = useRef(0);

  const [cameraState, setCameraState] = useState('initializing'); // initializing | active | stopping | error
  const [errorMsg, setErrorMsg] = useState('');
  const [liveState, setLiveState] = useState({
    pose_detected: false,
    total: 0,
    correct: 0,
    incorrect: 0,
    accuracy: 0,
    hold_seconds: 0,
    good_hold_seconds: 0,
    status: 'CONNECTING',
    feedback: 'Starting camera and connecting pose analyzer...',
    form_quality: 'neutral',
    primary_angle: 0,
    elapsed_seconds: 0,
  });

  const cleanupMediaAndSocket = useCallback(() => {
    sessionIdRef.current += 1;
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    inFlightRef.current = false;

    if (wsRef.current) {
      try {
        if (wsRef.current.readyState === WebSocket.OPEN || wsRef.current.readyState === WebSocket.CONNECTING) {
          wsRef.current.close();
        }
      } catch {
        // Ignore close errors during cleanup
      }
      wsRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const drawSkeleton = useCallback((landmarks) => {
    const canvas = overlayRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    const width = video.videoWidth || 640;
    const height = video.videoHeight || 480;
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }

    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, width, height);

    if (!landmarks || landmarks.length === 0) return;

    const conns = connectionsRef.current || [];
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#06b6d4';
    for (const [startIdx, endIdx] of conns) {
      const a = landmarks[startIdx];
      const b = landmarks[endIdx];
      if (!a || !b) continue;
      ctx.beginPath();
      ctx.moveTo(a[0] * width, a[1] * height);
      ctx.lineTo(b[0] * width, b[1] * height);
      ctx.stroke();
    }

    ctx.fillStyle = '#8b5cf6';
    for (const pt of landmarks) {
      ctx.beginPath();
      ctx.arc(pt[0] * width, pt[1] * height, 4.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }, []);

  const startLiveSession = useCallback(async (isRetry = false) => {
    cleanupMediaAndSocket();
    const mySessionId = sessionIdRef.current;
    stoppingRef.current = false;
    if (isRetry) {
      setErrorMsg('');
      setCameraState('initializing');
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraState('error');
      setErrorMsg('Camera access is not supported in this browser or context. Try localhost or HTTPS, or upload a recorded video instead.');
      return;
    }

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      });
    } catch (err) {
      if (sessionIdRef.current !== mySessionId) return;
      setCameraState('error');
      if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
        setErrorMsg('Camera permission was denied. Please allow camera access in your browser and try again.');
      } else if (err?.name === 'NotFoundError' || err?.name === 'DevicesNotFoundError') {
        setErrorMsg('No camera device was detected. Connect a webcam or upload a recorded video.');
      } else if (err?.name === 'NotReadableError') {
        setErrorMsg('Camera is currently in use by another application.');
      } else {
        setErrorMsg(err?.message || 'Unable to access your webcam.');
      }
      return;
    }

    if (sessionIdRef.current !== mySessionId) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }

    streamRef.current = stream;
    if (videoRef.current) {
      videoRef.current.srcObject = stream;
      try {
        await videoRef.current.play();
      } catch {
        // AutoPlay with muted playsInline usually succeeds immediately
      }
    }

    const token = localStorage.getItem('token') || '';
    const wsOrigin = API_ORIGIN.replace(/^http/i, 'ws');
    const wsUrl = `${wsOrigin}/api/workout/live/${encodeURIComponent(exercise.name)}?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'ready') {
          connectionsRef.current = data.connections || [];
          setCameraState('active');
          setLiveState((prev) => ({
            ...prev,
            status: 'READY',
            feedback: 'Camera active — position your body in frame to begin.',
          }));

          if (!captureCanvasRef.current) {
            captureCanvasRef.current = document.createElement('canvas');
          }

          intervalRef.current = setInterval(() => {
            if (
              stoppingRef.current ||
              inFlightRef.current ||
              !wsRef.current ||
              wsRef.current.readyState !== WebSocket.OPEN
            ) {
              return;
            }
            const video = videoRef.current;
            if (!video || video.readyState < 2 || video.videoWidth === 0) {
              return;
            }

            const maxW = 640;
            const scale = Math.min(1, maxW / video.videoWidth);
            const targetW = Math.round(video.videoWidth * scale);
            const targetH = Math.round(video.videoHeight * scale);
            const capCanvas = captureCanvasRef.current;
            if (capCanvas.width !== targetW || capCanvas.height !== targetH) {
              capCanvas.width = targetW;
              capCanvas.height = targetH;
            }
            const ctx = capCanvas.getContext('2d');
            ctx.drawImage(video, 0, 0, targetW, targetH);

            inFlightRef.current = true;
            capCanvas.toBlob(
              (blob) => {
                if (
                  blob &&
                  !stoppingRef.current &&
                  wsRef.current &&
                  wsRef.current.readyState === WebSocket.OPEN
                ) {
                  wsRef.current.send(blob);
                } else {
                  inFlightRef.current = false;
                }
              },
              'image/jpeg',
              0.72
            );
          }, 95);
        } else if (data.type === 'frame_result') {
          inFlightRef.current = false;
          drawSkeleton(data.landmarks);
          setLiveState({
            pose_detected: Boolean(data.pose_detected),
            total: data.total ?? 0,
            correct: data.correct ?? 0,
            incorrect: data.incorrect ?? 0,
            accuracy: data.accuracy ?? 0,
            hold_seconds: data.hold_seconds ?? 0,
            good_hold_seconds: data.good_hold_seconds ?? 0,
            status: data.status || 'TRACKING',
            feedback: data.feedback || '',
            form_quality: data.form_quality || 'neutral',
            primary_angle: data.primary_angle ?? 0,
            elapsed_seconds: data.elapsed_seconds ?? 0,
          });
        } else if (data.type === 'summary') {
          inFlightRef.current = false;
          cleanupMediaAndSocket();
          onSessionComplete({ ...data, source: 'live' });
        } else if (data.type === 'error') {
          inFlightRef.current = false;
          setCameraState('error');
          setErrorMsg(data.message || 'Live pose analysis error.');
          cleanupMediaAndSocket();
        }
      } catch {
        inFlightRef.current = false;
      }
    };

    ws.onerror = () => {
      if (!stoppingRef.current) {
        setCameraState('error');
        setErrorMsg('Could not connect to the live workout WebSocket server.');
        cleanupMediaAndSocket();
      }
    };

    ws.onclose = () => {
      inFlightRef.current = false;
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [cleanupMediaAndSocket, drawSkeleton, exercise.name, onSessionComplete]);

  useEffect(() => {
    let active = true;
    const init = async () => {
      if (active) {
        await startLiveSession(false);
      }
    };
    init();
    return () => {
      active = false;
      cleanupMediaAndSocket();
    };
  }, [startLiveSession, cleanupMediaAndSocket]);

  const handleStopSession = () => {
    if (stoppingRef.current) return;
    stoppingRef.current = true;
    setCameraState('stopping');
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ action: 'stop' }));
      setTimeout(() => {
        if (wsRef.current === ws) {
          cleanupMediaAndSocket();
          onBack();
        }
      }, 4000);
    } else {
      cleanupMediaAndSocket();
      onBack();
    }
  };

  const handleCancel = () => {
    stoppingRef.current = true;
    cleanupMediaAndSocket();
    onBack();
  };

  const isHold = exercise.metric_type === 'hold' || exercise.type === 'time';

  return (
    <div className="glass-card" style={{ marginBottom: '2rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginBottom: '1.25rem' }}>
        <div>
          <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Camera color="var(--accent-secondary)" size={24} /> Live {exercise.name} Session
          </h2>
          {exercise.target && (
            <p style={{ margin: '4px 0 0', fontSize: '0.92rem' }}>
              Target: {exercise.type === 'reps' ? `${exercise.target} Reps` : `${exercise.target} Seconds`} · Real-time AI pose analysis
            </p>
          )}
        </div>

        <button type="button" onClick={handleCancel} className="btn-secondary" style={{ padding: '8px 16px', fontSize: '0.92rem' }}>
          <ArrowLeft size={16} /> Back to Workout
        </button>
      </div>

      {cameraState === 'error' ? (
        <div style={{ textAlign: 'center', padding: '2rem 1rem' }}>
          <div className="status-banner error" style={{ justifyContent: 'center', maxWidth: '620px', margin: '0 auto 1.25rem' }}>
            <AlertCircle size={18} style={{ flexShrink: 0 }} />
            <span>{errorMsg}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <button type="button" onClick={() => startLiveSession(true)} className="btn-primary">
              Retry Camera
            </button>
            <button type="button" onClick={handleCancel} className="btn-secondary">
              Return &amp; Upload Video Instead
            </button>
          </div>
        </div>
      ) : (
        <div className="live-grid">
          <div>
            <div className="live-video-wrapper">
              <video ref={videoRef} className="live-video-el" autoPlay playsInline muted />
              <canvas ref={overlayRef} className="live-overlay-canvas" />
              {cameraState === 'initializing' && (
                <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: 'rgba(15, 23, 42, 0.75)', gap: '10px' }}>
                  <Loader2 className="spinning" size={34} />
                  <span>Starting webcam &amp; pose detector...</span>
                </div>
              )}
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
              <span>
                Pose: <strong style={{ color: liveState.pose_detected ? 'var(--success)' : 'var(--warning)' }}>
                  {liveState.pose_detected ? 'Detected' : 'Waiting for body in frame'}
                </strong>
              </span>
              <span>Elapsed: <strong>{Number(liveState.elapsed_seconds).toFixed(1)}s</strong></span>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div className={`feedback-box ${liveState.form_quality}`}>
              <div style={{ fontSize: '0.78rem', textTransform: 'uppercase', letterSpacing: '0.05em', opacity: 0.85, marginBottom: '4px' }}>
                Live Pose Feedback · {liveState.status}
              </div>
              <div style={{ fontSize: '1.05rem', fontWeight: 600 }}>{liveState.feedback}</div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
              {isHold ? (
                <>
                  <div style={{ background: 'rgba(255,255,255,0.04)', padding: '12px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Hold Duration</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{Number(liveState.hold_seconds).toFixed(1)}s</div>
                  </div>
                  <div style={{ background: 'rgba(16,185,129,0.12)', padding: '12px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Strong Form Time</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--success)' }}>
                      {Number(liveState.good_hold_seconds).toFixed(1)}s
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <div style={{ background: 'rgba(255,255,255,0.04)', padding: '12px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Total Reps</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{liveState.total}</div>
                  </div>
                  <div style={{ background: 'rgba(16,185,129,0.12)', padding: '12px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Correct Reps</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--success)' }}>{liveState.correct}</div>
                  </div>
                  <div style={{ background: 'rgba(239,68,68,0.12)', padding: '12px', borderRadius: '12px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Incorrect Reps</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--danger)' }}>{liveState.incorrect}</div>
                  </div>
                </>
              )}

              <div style={{ background: 'rgba(139,92,246,0.14)', padding: '12px', borderRadius: '12px' }}>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Form Accuracy</div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#c4b5fd' }}>
                  {Number(liveState.accuracy).toFixed(1)}%
                </div>
              </div>
            </div>

            {liveState.primary_angle > 0 && (
              <div style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Activity size={16} color="var(--accent-secondary)" />
                Measured Joint Angle: <strong style={{ color: 'var(--text-primary)' }}>{Math.round(liveState.primary_angle)}°</strong>
              </div>
            )}

            <button
              type="button"
              onClick={handleStopSession}
              className="btn-danger"
              style={{ width: '100%', padding: '14px', marginTop: 'auto' }}
              disabled={cameraState !== 'active'}
            >
              {cameraState === 'stopping' ? (
                <>
                  <Loader2 className="spinning" size={18} /> Saving Summary...
                </>
              ) : (
                <>
                  <Square size={18} /> Stop Session &amp; Save
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default LiveWorkoutSession;
