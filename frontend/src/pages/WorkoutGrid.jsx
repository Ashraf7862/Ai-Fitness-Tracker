import React, { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import api, { API_ORIGIN, getErrorMessage } from '../services/api';
import LiveWorkoutSession from '../components/LiveWorkoutSession';
import {
  Camera,
  UploadCloud,
  CheckCircle,
  AlertCircle,
  Loader2,
  X,
  Film,
  Sparkles,
} from 'lucide-react';

const WorkoutGrid = () => {
  const [dailyPlan, setDailyPlan] = useState(null);
  const [supportedExercises, setSupportedExercises] = useState([]);
  const [selectedFreeExercise, setSelectedFreeExercise] = useState('Push-ups');
  const [activeLiveExercise, setActiveLiveExercise] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploadingExercise, setUploadingExercise] = useState(null);
  const [status, setStatus] = useState({ type: '', text: '' });
  const [analysisResult, setAnalysisResult] = useState(null);

  const fetchWorkoutData = useCallback(async () => {
    try {
      const [planRes, supRes] = await Promise.all([
        api.get('/workout/daily').catch((err) => {
          if (err?.response?.status === 404) return { data: null };
          throw err;
        }),
        api.get('/workout/supported-exercises').catch(() => ({ data: { exercises: [] } })),
      ]);
      setDailyPlan(planRes.data);
      const list = supRes.data?.exercises || [];
      setSupportedExercises(list);
      if (list.length > 0 && !list.some((item) => item.name === selectedFreeExercise)) {
        setSelectedFreeExercise(list[0].name);
      }
    } catch (err) {
      setStatus({ type: 'error', text: getErrorMessage(err, 'Failed to load workout plan.') });
    } finally {
      setLoading(false);
    }
  }, [selectedFreeExercise]);

  useEffect(() => {
    fetchWorkoutData();
  }, [fetchWorkoutData]);

  const handleStartLive = (exercise) => {
    setStatus({ type: '', text: '' });
    setAnalysisResult(null);
    setActiveLiveExercise(exercise);
  };

  const handleLiveComplete = async (summary) => {
    setActiveLiveExercise(null);
    setAnalysisResult(summary);
    if (summary.saved) {
      setStatus({
        type: 'success',
        text: `${summary.exercise} live session completed and saved (${summary.duration_seconds}s).`,
      });
    } else {
      setStatus({
        type: 'info',
        text: summary.save_note || 'Live session ended without recorded reps or hold duration.',
      });
    }
    await fetchWorkoutData();
  };

  const handleUpload = async (e, exerciseName) => {
    const input = e.target;
    const file = input.files?.[0];
    input.value = '';
    if (!file || uploadingExercise) return;

    setUploadingExercise(exerciseName);
    setStatus({ type: 'info', text: `Uploading and analyzing ${exerciseName} video...` });

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.post(
        `/workout/upload_video/${encodeURIComponent(exerciseName)}`,
        formData
      );
      setAnalysisResult({ ...res.data, source: 'upload' });
      setStatus({
        type: 'success',
        text: `${res.data.exercise} video analyzed and saved (${res.data.duration_seconds}s).`,
      });
      await fetchWorkoutData();
    } catch (err) {
      setStatus({
        type: 'error',
        text: getErrorMessage(err, `Failed to analyze ${exerciseName} video.`),
      });
    } finally {
      setUploadingExercise(null);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', marginTop: '5rem' }}>
        <Loader2 className="spinning" size={40} />
      </div>
    );
  }

  if (activeLiveExercise) {
    return (
      <LiveWorkoutSession
        exercise={activeLiveExercise}
        onBack={() => setActiveLiveExercise(null)}
        onSessionComplete={handleLiveComplete}
      />
    );
  }

  const progressPct =
    dailyPlan && dailyPlan.total_exercises > 0
      ? Math.min(100, Math.round((dailyPlan.completed_exercises / dailyPlan.total_exercises) * 100))
      : 0;

  return (
    <div>
      {status.text && (
        <div className={`status-banner ${status.type}`}>
          {status.type === 'error' ? <AlertCircle size={18} /> : <CheckCircle size={18} />}
          <span>{status.text}</span>
        </div>
      )}

      {analysisResult && (
        <div className="glass-card" style={{ marginBottom: '2rem', borderColor: 'rgba(6, 182, 212, 0.45)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px', marginBottom: '1rem' }}>
            <div>
              <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Film size={22} color="var(--accent-secondary)" /> {analysisResult.exercise} Session Summary
              </h2>
              <p style={{ margin: '4px 0 0', fontSize: '0.88rem' }}>
                AI-based pose analysis · {analysisResult.source === 'live' ? 'Live Camera' : 'Recorded Video'} · Performance:{' '}
                <strong style={{ color: 'var(--accent-secondary)' }}>{analysisResult.overall_performance || 'Recorded'}</strong>
              </p>
            </div>
            <button
              type="button"
              onClick={() => setAnalysisResult(null)}
              className="btn-secondary"
              style={{ padding: '6px 10px' }}
              aria-label="Close analysis results"
            >
              <X size={16} />
            </button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '12px', marginBottom: '1.25rem' }}>
            {analysisResult.metric_type === 'hold' ? (
              <>
                <div style={{ background: 'rgba(255,255,255,0.04)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Hold Duration</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{analysisResult.hold_seconds}s</div>
                </div>
                <div style={{ background: 'rgba(16,185,129,0.1)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Good Alignment</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--success)' }}>
                    {analysisResult.good_hold_seconds}s
                  </div>
                </div>
                <div style={{ background: 'rgba(245,158,11,0.1)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Medium / Poor</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--warning)' }}>
                    {analysisResult.medium_frames}f / {analysisResult.poor_frames}f
                  </div>
                </div>
              </>
            ) : (
              <>
                <div style={{ background: 'rgba(255,255,255,0.04)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Total Reps</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{analysisResult.total}</div>
                </div>
                <div style={{ background: 'rgba(16,185,129,0.1)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Correct Reps</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--success)' }}>{analysisResult.correct}</div>
                </div>
                <div style={{ background: 'rgba(239,68,68,0.1)', padding: '12px', borderRadius: '12px' }}>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Incorrect Reps</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--danger)' }}>{analysisResult.incorrect}</div>
                </div>
              </>
            )}

            <div style={{ background: 'rgba(139,92,246,0.12)', padding: '12px', borderRadius: '12px' }}>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Form Accuracy</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#c4b5fd' }}>
                {Number(analysisResult.accuracy).toFixed(1)}%
              </div>
            </div>
            <div style={{ background: 'rgba(255,255,255,0.04)', padding: '12px', borderRadius: '12px' }}>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Duration</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{analysisResult.duration_seconds}s</div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px' }}>
            {analysisResult.did_well?.length > 0 && (
              <div style={{ background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.25)', borderRadius: '12px', padding: '14px' }}>
                <h4 style={{ color: 'var(--success)', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Sparkles size={16} /> What You Did Well
                </h4>
                <ul style={{ paddingLeft: '1.1rem', color: 'var(--text-primary)', fontSize: '0.92rem', lineHeight: 1.5 }}>
                  {analysisResult.did_well.map((note, idx) => (
                    <li key={idx}>{note}</li>
                  ))}
                </ul>
              </div>
            )}

            {analysisResult.to_improve?.length > 0 && (
              <div style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.25)', borderRadius: '12px', padding: '14px' }}>
                <h4 style={{ color: '#fcd34d', marginBottom: '0.5rem' }}>What To Improve</h4>
                <ul style={{ paddingLeft: '1.1rem', color: 'var(--text-primary)', fontSize: '0.92rem', lineHeight: 1.5 }}>
                  {analysisResult.to_improve.map((note, idx) => (
                    <li key={idx}>{note}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {analysisResult.video_url && (
            <div style={{ marginTop: '1.25rem' }}>
              <h4 style={{ marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Processed Video Playback</h4>
              <video
                key={analysisResult.video_url}
                controls
                preload="metadata"
                src={`${API_ORIGIN}${analysisResult.video_url}`}
                style={{ width: '100%', maxHeight: '420px', borderRadius: '12px', background: '#000' }}
              />
            </div>
          )}
        </div>
      )}

      {!dailyPlan ? (
        <div className="glass-card" style={{ textAlign: 'center', padding: '3rem 2rem', marginBottom: '2rem' }}>
          <h2>No Active Workout Plan</h2>
          <p style={{ marginBottom: '1.25rem' }}>
            Complete your profile to generate a personalized daily workout plan.
          </p>
          <Link to="/profile" className="btn-primary" style={{ textDecoration: 'none' }}>
            Go to Profile
          </Link>
        </div>
      ) : (
        <div style={{ marginBottom: '2.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px', marginBottom: '1rem' }}>
            <div>
              <h1 className="page-title">Today&apos;s Workout</h1>
              <p>
                Goal: {dailyPlan.goal} · Daily Burn Target: {Math.round(dailyPlan.required_calories || 0)} kcal ·{' '}
                <strong>{dailyPlan.completed_exercises} / {dailyPlan.total_exercises}</strong> exercises completed
              </p>
            </div>
            {dailyPlan.completion_status === 'Completed' ? (
              <div style={{ background: 'rgba(16,185,129,0.2)', color: 'var(--success)', padding: '10px 20px', borderRadius: '20px', fontWeight: 'bold', display: 'flex', gap: '8px', alignItems: 'center' }}>
                <CheckCircle size={20} /> Completed
              </div>
            ) : (
              <div style={{ background: 'rgba(255,255,255,0.08)', color: 'var(--text-secondary)', padding: '10px 20px', borderRadius: '20px', fontWeight: 600 }}>
                {dailyPlan.completion_status}
              </div>
            )}
          </div>

          <div className="progress-track" style={{ marginBottom: '1.75rem' }}>
            <div className="progress-fill" style={{ width: `${progressPct}%` }} />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(295px, 1fr))', gap: '20px' }}>
            {dailyPlan.exercises.map((ex, idx) => {
              const isUploadingThis = uploadingExercise === ex.name;
              const isHold = ex.type === 'time' || ex.metric_type === 'hold';
              const progressLabel = isHold
                ? `${Math.round(ex.logged_duration_seconds || 0)}s / ${ex.target}s logged`
                : `${ex.logged_reps || 0} / ${ex.target} reps logged`;

              return (
                <div key={`${ex.name}-${idx}`} className="glass-card" style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px' }}>
                    <h3 style={{ fontSize: '1.2rem', margin: 0 }}>{ex.name}</h3>
                    {ex.completed && (
                      <span style={{ background: 'rgba(16,185,129,0.2)', color: 'var(--success)', padding: '4px 10px', borderRadius: '999px', fontSize: '0.78rem', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                        <CheckCircle size={13} /> Done
                      </span>
                    )}
                  </div>

                  <p style={{ color: 'var(--accent-secondary)', fontWeight: 600, margin: 0 }}>
                    Target: {ex.type === 'reps' ? `${ex.target} Reps` : `${ex.target} Seconds`}
                  </p>

                  <p style={{ fontSize: '0.88rem', margin: 0 }}>
                    {progressLabel}
                    {ex.sessions_count > 0 ? ` · Best Accuracy: ${ex.best_accuracy}%` : ''}
                  </p>

                  <div style={{ marginTop: 'auto', paddingTop: '10px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {!ex.supported ? (
                      <div style={{ color: 'var(--warning)', fontSize: '0.88rem', padding: '10px', borderRadius: '10px', background: 'rgba(245, 158, 11, 0.1)' }}>
                        Pose analysis unsupported for this exercise.
                      </div>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => handleStartLive(ex)}
                          className="btn-primary"
                          style={{ width: '100%', padding: '11px 14px', fontSize: '0.95rem' }}
                          disabled={Boolean(uploadingExercise)}
                        >
                          <Camera size={17} /> Start Live Workout
                        </button>

                        <label
                          className="btn-secondary"
                          style={{
                            width: '100%',
                            padding: '9px 14px',
                            fontSize: '0.88rem',
                            opacity: uploadingExercise && !isUploadingThis ? 0.55 : 1,
                            pointerEvents: uploadingExercise ? 'none' : 'auto',
                          }}
                        >
                          {isUploadingThis ? (
                            <>
                              <Loader2 className="spinning" size={15} /> Analyzing Video...
                            </>
                          ) : (
                            <>
                              <UploadCloud size={15} /> Upload Recorded Video
                            </>
                          )}
                          <input
                            type="file"
                            accept="video/*"
                            disabled={Boolean(uploadingExercise)}
                            style={{ display: 'none' }}
                            onChange={(e) => handleUpload(e, ex.name)}
                          />
                        </label>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {supportedExercises.length > 0 && (
        <div className="glass-card">
          <h3 style={{ marginBottom: '0.4rem' }}>Practice Any Supported Exercise</h3>
          <p style={{ marginBottom: '1rem', fontSize: '0.92rem' }}>
            Start a live camera session or upload a video for any supported exercise.
          </p>
          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
            <select
              className="input-field"
              style={{ flex: 1, minWidth: '220px', margin: 0 }}
              value={selectedFreeExercise}
              onChange={(e) => setSelectedFreeExercise(e.target.value)}
            >
              {supportedExercises.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name} ({item.metric_type === 'hold' ? 'Posture Hold' : 'Repetition Counter'})
                </option>
              ))}
            </select>

            <button
              type="button"
              className="btn-primary"
              style={{ padding: '12px 18px' }}
              disabled={Boolean(uploadingExercise)}
              onClick={() => {
                const chosen = supportedExercises.find((i) => i.name === selectedFreeExercise);
                if (chosen) handleStartLive(chosen);
              }}
            >
              <Camera size={17} /> Start Live Workout
            </button>

            <label
              className="btn-secondary"
              style={{
                padding: '12px 18px',
                pointerEvents: uploadingExercise ? 'none' : 'auto',
                opacity: uploadingExercise ? 0.6 : 1,
              }}
            >
              {uploadingExercise === selectedFreeExercise ? (
                <>
                  <Loader2 className="spinning" size={16} /> Analyzing...
                </>
              ) : (
                <>
                  <UploadCloud size={16} /> Upload Video
                </>
              )}
              <input
                type="file"
                accept="video/*"
                disabled={Boolean(uploadingExercise)}
                style={{ display: 'none' }}
                onChange={(e) => handleUpload(e, selectedFreeExercise)}
              />
            </label>
          </div>
        </div>
      )}
    </div>
  );
};

export default WorkoutGrid;
