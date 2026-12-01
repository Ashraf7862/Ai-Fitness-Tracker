import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { getErrorMessage } from '../services/api';
import { Flame, Calendar, Target, Award, Loader2, ArrowRight } from 'lucide-react';

const Dashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const res = await api.get('/dashboard/');
        setData(res.data);
      } catch (err) {
        setError(getErrorMessage(err, 'Failed to load dashboard data.'));
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, []);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', marginTop: '5rem' }}>
        <Loader2 className="spinning" size={40} />
      </div>
    );
  }

  if (error) {
    return <div className="status-banner error">{error}</div>;
  }

  return (
    <div>
      <h1 className="page-title">Dashboard</h1>
      <p style={{ marginBottom: '2rem' }}>Track your real workout sessions, calories, and daily progress.</p>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '20px', marginBottom: '2rem' }}>
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ background: 'rgba(239, 68, 68, 0.2)', padding: '14px', borderRadius: '50%' }}>
            <Flame color="var(--danger)" size={28} />
          </div>
          <div>
            <h3 style={{ fontSize: '1.85rem', margin: 0 }}>{data?.streak ?? 0}</h3>
            <p style={{ margin: 0, fontSize: '0.9rem' }}>Day Streak</p>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ background: 'rgba(245, 158, 11, 0.2)', padding: '14px', borderRadius: '50%' }}>
            <Target color="#f59e0b" size={28} />
          </div>
          <div>
            <h3 style={{ fontSize: '1.85rem', margin: 0 }}>{data?.calories_burned_today ?? 0}</h3>
            <p style={{ margin: 0, fontSize: '0.9rem' }}>
              Calories Today (Total: {data?.total_calories_burned ?? 0})
            </p>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ background: 'rgba(16, 185, 129, 0.2)', padding: '14px', borderRadius: '50%' }}>
            <Calendar color="var(--success)" size={28} />
          </div>
          <div>
            <h3 style={{ fontSize: '1.85rem', margin: 0 }}>{data?.total_workouts ?? 0}</h3>
            <p style={{ margin: 0, fontSize: '0.9rem' }}>
              Total Sessions (Today: {data?.today_workouts ?? 0})
            </p>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ background: 'rgba(139, 92, 246, 0.2)', padding: '14px', borderRadius: '50%' }}>
            <Award color="var(--accent-primary)" size={28} />
          </div>
          <div>
            <h3 style={{ fontSize: '1.85rem', margin: 0 }}>{data?.average_accuracy ?? 0}%</h3>
            <p style={{ margin: 0, fontSize: '0.9rem' }}>
              Avg Accuracy ({data?.total_duration_minutes ?? 0} mins)
            </p>
          </div>
        </div>
      </div>

      <div className="glass-card" style={{ marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        {data?.today_plan ? (
          <>
            <div>
              <h2 style={{ marginBottom: '0.35rem' }}>Today&apos;s Workout Plan</h2>
              <p style={{ margin: 0 }}>
                Status: <strong style={{ color: data.today_plan.status === 'Completed' ? 'var(--success)' : 'var(--accent-secondary)' }}>{data.today_plan.status}</strong> ·{' '}
                {data.today_plan.completed_exercises} / {data.today_plan.total_exercises} exercises completed
              </p>
            </div>
            <Link to="/workout" className="btn-primary" style={{ textDecoration: 'none' }}>
              Go to Today&apos;s Workout <ArrowRight size={16} />
            </Link>
          </>
        ) : (
          <>
            <div>
              <h2 style={{ marginBottom: '0.35rem' }}>No Active Workout Plan</h2>
              <p style={{ margin: 0 }}>Set up your profile to generate a personalized daily workout schedule.</p>
            </div>
            <Link to="/profile" className="btn-primary" style={{ textDecoration: 'none' }}>
              Set Up Profile <ArrowRight size={16} />
            </Link>
          </>
        )}
      </div>

      {data?.progress_trend?.length > 0 && (
        <div className="glass-card" style={{ marginBottom: '2rem' }}>
          <h2 style={{ marginBottom: '1rem' }}>Accuracy Progress Over Time</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {data.progress_trend.map((day) => (
              <div key={day.date} style={{ display: 'grid', gridTemplateColumns: '110px 1fr 90px', alignItems: 'center', gap: '12px' }}>
                <span style={{ fontSize: '0.88rem', color: 'var(--text-secondary)' }}>{day.date}</span>
                <div className="progress-track">
                  <div className="progress-fill" style={{ width: `${Math.min(100, day.avg_accuracy)}%` }} />
                </div>
                <span style={{ fontSize: '0.88rem', textAlign: 'right', color: 'var(--accent-secondary)', fontWeight: 600 }}>
                  {day.avg_accuracy}% ({day.sessions})
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="glass-card">
        <h2 style={{ marginBottom: '1rem' }}>Recent Workout History</h2>
        {!data?.recent_sessions || data.recent_sessions.length === 0 ? (
          <p style={{ margin: 0 }}>No workout sessions recorded yet. Start a live workout or upload an exercise video to get started.</p>
        ) : (
          <div className="history-table-wrap">
            <table className="history-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Exercise</th>
                  <th>Duration</th>
                  <th>Result</th>
                  <th>Accuracy</th>
                  <th>Calories</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_sessions.map((sess) => (
                  <tr key={sess.session_id}>
                    <td>{sess.date}</td>
                    <td style={{ fontWeight: 600 }}>{sess.exercise_name}</td>
                    <td>{sess.duration_minutes} min</td>
                    <td>
                      {sess.metric_type === 'hold'
                        ? `${Math.round(sess.duration_seconds || sess.duration_minutes * 60)}s hold`
                        : `${sess.correct_reps}/${sess.total_reps} reps`}
                    </td>
                    <td style={{ color: 'var(--accent-secondary)' }}>{sess.accuracy}%</td>
                    <td>{sess.calories_burned} kcal</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
