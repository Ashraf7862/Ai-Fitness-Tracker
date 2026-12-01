import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { getErrorMessage } from '../services/api';
import { Loader2, RefreshCw, Calendar, ArrowRight } from 'lucide-react';

const ProfileSetup = () => {
  const [profile, setProfile] = useState({
    gender: 'Male',
    age: '25',
    weight: '70',
    height: '175',
    working_hours: '8',
    preferred_time: 'Morning',
    fitness_goal: 'Fat loss',
    plan_duration: 1,
    fitness_level: 'Beginner',
  });
  const [hasActivePlan, setHasActivePlan] = useState(false);
  const [planPreview, setPlanPreview] = useState(null);
  const [pageLoading, setPageLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [status, setStatus] = useState({ type: '', text: '' });

  useEffect(() => {
    const loadProfileAndPlan = async () => {
      try {
        const res = await api.get('/profile/');
        if (res.data) {
          setProfile({
            gender: res.data.gender || 'Male',
            age: res.data.age != null ? String(res.data.age) : '25',
            weight: res.data.weight != null ? String(res.data.weight) : '70',
            height: res.data.height != null ? String(res.data.height) : '175',
            working_hours: res.data.working_hours != null ? String(res.data.working_hours) : '8',
            preferred_time: res.data.preferred_time || 'Morning',
            fitness_goal: res.data.fitness_goal || 'Fat loss',
            plan_duration: res.data.plan_duration || 1,
            fitness_level: res.data.fitness_level || 'Beginner',
          });
        }
      } catch (err) {
        if (err?.response?.status !== 404) {
          setStatus({ type: 'error', text: getErrorMessage(err, 'Failed to load profile.') });
        }
      }

      try {
        const planRes = await api.get('/workout/daily');
        if (planRes.data) {
          setHasActivePlan(true);
          setPlanPreview({
            goal: planRes.data.goal,
            total_days: planRes.data.total_days,
            start_date: planRes.data.start_date,
            end_date: planRes.data.end_date,
            required_calories: planRes.data.required_calories,
            today_exercises: planRes.data.exercises || [],
          });
        }
      } catch (err) {
        if (err?.response?.status === 404) {
          setHasActivePlan(false);
          setPlanPreview(null);
        }
      } finally {
        setPageLoading(false);
      }
    };
    loadProfileAndPlan();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ type: '', text: '' });

    const ageNum = parseInt(profile.age, 10);
    const weightNum = parseFloat(profile.weight);
    const heightNum = parseFloat(profile.height);
    const workingHoursNum = profile.working_hours === '' ? 0 : parseFloat(profile.working_hours);

    if (Number.isNaN(ageNum) || ageNum < 10 || ageNum > 100) {
      setStatus({ type: 'error', text: 'Please enter a valid age between 10 and 100.' });
      return;
    }
    if (Number.isNaN(weightNum) || weightNum < 20 || weightNum > 300) {
      setStatus({ type: 'error', text: 'Please enter a valid weight between 20 and 300 kg.' });
      return;
    }
    if (Number.isNaN(heightNum) || heightNum < 80 || heightNum > 250) {
      setStatus({ type: 'error', text: 'Please enter a valid height between 80 and 250 cm.' });
      return;
    }
    if (Number.isNaN(workingHoursNum) || workingHoursNum < 0 || workingHoursNum > 24) {
      setStatus({ type: 'error', text: 'Working hours must be between 0 and 24.' });
      return;
    }

    setSaving(true);
    try {
      const payload = {
        gender: profile.gender,
        age: ageNum,
        weight: weightNum,
        height: heightNum,
        working_hours: workingHoursNum,
        preferred_time: profile.preferred_time,
        fitness_goal: profile.fitness_goal,
        plan_duration: Number(profile.plan_duration) || 1,
        fitness_level: profile.fitness_level,
      };
      const res = await api.post('/profile/', payload);
      if (res.data?.has_active_plan && res.data?.plan_summary) {
        setHasActivePlan(true);
        setPlanPreview(res.data.plan_summary);
      }

      if (res.data?.plan_generated) {
        setStatus({ type: 'success', text: 'Profile saved and personalized workout plan generated.' });
      } else {
        setStatus({
          type: 'success',
          text: 'Profile updated. Use "Regenerate Plan" below if you want to replace your current active plan with these new settings.',
        });
      }
    } catch (err) {
      setStatus({ type: 'error', text: getErrorMessage(err, 'Error saving profile.') });
    } finally {
      setSaving(false);
    }
  };

  const handleRegenerate = async () => {
    setStatus({ type: '', text: '' });
    setRegenerating(true);
    try {
      const res = await api.post('/workout/regenerate');
      setHasActivePlan(true);
      setPlanPreview({
        goal: res.data.goal,
        total_days: res.data.total_days,
        start_date: res.data.start_date,
        end_date: res.data.end_date,
        required_calories: res.data.required_calories,
        today_exercises: res.data.exercises || [],
      });
      setStatus({ type: 'success', text: 'Workout plan regenerated from your saved profile.' });
    } catch (err) {
      setStatus({ type: 'error', text: getErrorMessage(err, 'Failed to regenerate workout plan.') });
    } finally {
      setRegenerating(false);
    }
  };

  if (pageLoading) {
    return (
      <div style={{ textAlign: 'center', marginTop: '5rem' }}>
        <Loader2 className="spinning" size={40} />
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '720px', margin: '0 auto' }}>
      <h1 className="page-title" style={{ textAlign: 'center' }}>Your Profile</h1>
      <p style={{ textAlign: 'center', marginBottom: '2rem' }}>
        {hasActivePlan
          ? 'Review or update your fitness profile and manage your active workout plan.'
          : 'Enter your fitness details to generate your personalized workout plan.'}
      </p>

      <div className="glass-card" style={{ marginBottom: '2rem' }}>
        {status.text && (
          <div className={`status-banner ${status.type}`} style={{ justifyContent: 'center' }}>
            {status.text}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '15px' }}>
            <div>
              <label htmlFor="profile-gender">Gender</label>
              <select
                id="profile-gender"
                className="input-field"
                value={profile.gender}
                onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
              >
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div>
              <label htmlFor="profile-preferred-time">Preferred Workout Time</label>
              <select
                id="profile-preferred-time"
                className="input-field"
                value={profile.preferred_time}
                onChange={(e) => setProfile({ ...profile, preferred_time: e.target.value })}
              >
                <option value="Morning">Morning</option>
                <option value="Evening">Evening</option>
                <option value="Night">Night</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '15px' }}>
            <div>
              <label htmlFor="profile-age">Age</label>
              <input
                id="profile-age"
                type="number"
                min="10"
                max="100"
                className="input-field"
                value={profile.age}
                onChange={(e) => setProfile({ ...profile, age: e.target.value })}
                required
              />
            </div>
            <div>
              <label htmlFor="profile-weight">Weight (kg)</label>
              <input
                id="profile-weight"
                type="number"
                step="0.1"
                min="20"
                max="300"
                className="input-field"
                value={profile.weight}
                onChange={(e) => setProfile({ ...profile, weight: e.target.value })}
                required
              />
            </div>
            <div>
              <label htmlFor="profile-height">Height (cm)</label>
              <input
                id="profile-height"
                type="number"
                step="0.1"
                min="80"
                max="250"
                className="input-field"
                value={profile.height}
                onChange={(e) => setProfile({ ...profile, height: e.target.value })}
                required
              />
            </div>
            <div>
              <label htmlFor="profile-working-hours">Work Hours / Day</label>
              <input
                id="profile-working-hours"
                type="number"
                step="0.5"
                min="0"
                max="24"
                className="input-field"
                value={profile.working_hours}
                onChange={(e) => setProfile({ ...profile, working_hours: e.target.value })}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '15px' }}>
            <div>
              <label htmlFor="profile-goal">Fitness Goal</label>
              <select
                id="profile-goal"
                className="input-field"
                value={profile.fitness_goal}
                onChange={(e) => setProfile({ ...profile, fitness_goal: e.target.value })}
              >
                <option value="Fat loss">Fat loss</option>
                <option value="Muscle gain">Muscle gain</option>
                <option value="General fitness">General fitness</option>
                <option value="Flexibility">Flexibility</option>
              </select>
            </div>

            <div>
              <label htmlFor="profile-level">Fitness Level</label>
              <select
                id="profile-level"
                className="input-field"
                value={profile.fitness_level}
                onChange={(e) => setProfile({ ...profile, fitness_level: e.target.value })}
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>

            <div>
              <label htmlFor="profile-duration">Plan Duration</label>
              <select
                id="profile-duration"
                className="input-field"
                value={profile.plan_duration}
                onChange={(e) => setProfile({ ...profile, plan_duration: parseInt(e.target.value, 10) })}
              >
                <option value={1}>1 Month (30 Days)</option>
                <option value={2}>2 Months (60 Days)</option>
                <option value={6}>6 Months (180 Days)</option>
              </select>
            </div>
          </div>

          <button type="submit" className="btn-primary" style={{ width: '100%', padding: '14px', marginTop: '0.5rem' }} disabled={saving || regenerating}>
            {saving ? (
              <Loader2 className="spinning" size={20} />
            ) : hasActivePlan ? (
              'Update Profile'
            ) : (
              'Save Profile & Generate Plan'
            )}
          </button>
        </form>
      </div>

      {hasActivePlan && planPreview && (
        <div className="glass-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginBottom: '1rem' }}>
            <div>
              <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Calendar size={22} color="var(--accent-secondary)" /> Active Workout Plan
              </h2>
              <p style={{ margin: '4px 0 0', fontSize: '0.92rem' }}>
                Goal: <strong style={{ color: 'var(--text-primary)' }}>{planPreview.goal}</strong> · {planPreview.total_days} Days ({planPreview.start_date} to {planPreview.end_date})
              </p>
            </div>
            <Link to="/workout" className="btn-primary" style={{ textDecoration: 'none', padding: '10px 18px', fontSize: '0.92rem' }}>
              Open Today&apos;s Workout <ArrowRight size={16} />
            </Link>
          </div>

          {planPreview.required_calories != null && (
            <p style={{ marginBottom: '1rem', fontSize: '0.92rem' }}>
              Daily Burn Target: <strong style={{ color: 'var(--accent-secondary)' }}>{Math.round(planPreview.required_calories)} kcal</strong>
            </p>
          )}

          <h4 style={{ marginBottom: '0.75rem', color: 'var(--text-secondary)' }}>Today&apos;s Scheduled Exercises</h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: '10px', marginBottom: '1.5rem' }}>
            {planPreview.today_exercises.map((ex, idx) => (
              <div
                key={`${ex.name}-${idx}`}
                style={{
                  background: 'rgba(255, 255, 255, 0.04)',
                  border: '1px solid var(--card-border)',
                  borderRadius: '12px',
                  padding: '10px 14px',
                }}
              >
                <div style={{ fontWeight: 600 }}>{ex.name}</div>
                <div style={{ color: 'var(--accent-secondary)', fontSize: '0.88rem' }}>
                  {ex.type === 'reps' ? `${ex.target} Reps` : `${ex.target} Seconds`}
                </div>
              </div>
            ))}
          </div>

          <div style={{ borderTop: '1px solid var(--card-border)', paddingTop: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
            <span style={{ fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
              Changed your goal, level, or plan duration? Replace your remaining schedule using your saved profile.
            </span>
            <button
              type="button"
              onClick={handleRegenerate}
              className="btn-secondary"
              style={{ padding: '10px 18px', fontSize: '0.9rem' }}
              disabled={saving || regenerating}
            >
              {regenerating ? <Loader2 className="spinning" size={16} /> : <RefreshCw size={16} />}
              Regenerate Plan
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProfileSetup;
