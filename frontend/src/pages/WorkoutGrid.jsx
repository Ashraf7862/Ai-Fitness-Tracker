import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { Play, UploadCloud, CheckCircle, Lock, Activity } from 'lucide-react';

const WorkoutGrid = () => {
  const [dailyPlan, setDailyPlan] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPlan = async () => {
      try {
        const res = await api.get('/workout/daily');
        setDailyPlan(res.data);
      } catch (error) {
        console.error(error);
      } finally {
        setLoading(false);
      }
    };
    fetchPlan();
  }, []);

  const handleUpload = async (e, exerciseName) => {
    const file = e.target.files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      alert(`Uploading and analyzing ${exerciseName}...`);
      const res = await api.post(`/workout/upload_video/${exerciseName}`, formData);
      alert(`Analysis complete! Accuracy: ${res.data.accuracy.toFixed(1)}%, Reps: ${res.data.total}`);
      if(dailyPlan.completion_status !== 'Completed') {
         await api.post(`/workout/complete/${dailyPlan.day_id}`);
         setDailyPlan({...dailyPlan, completion_status: 'Completed'});
      }
    } catch (err) {
      alert("Error analyzing video");
      console.error(err);
    }
  };

  if (loading) return <div style={{ textAlign: 'center', marginTop: '5rem' }}><Activity className="spinning" size={40} /></div>;

  if (!dailyPlan) {
    return (
      <div className="glass-card" style={{ textAlign: 'center', padding: '4rem 2rem' }}>
        <h2>No Active Workout Plan</h2>
        <p>Please complete your profile to generate a personalized plan.</p>
        <a href="/profile" className="btn-primary" style={{ marginTop: '1rem', textDecoration: 'none' }}>Go to Profile</a>
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <div>
          <h1 className="page-title">Today's Workout</h1>
          <p>Complete your exercises to keep your streak! Goal: {dailyPlan.required_calories} kcal</p>
        </div>
        {dailyPlan.completion_status === 'Completed' && (
          <div style={{ background: 'rgba(16,185,129,0.2)', color: 'var(--success)', padding: '10px 20px', borderRadius: '20px', fontWeight: 'bold', display: 'flex', gap: '8px', alignItems:'center' }}>
            <CheckCircle size={20} /> Completed
          </div>
        )}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '20px' }}>
        {dailyPlan.exercises.map((ex, idx) => (
          <div key={idx} className="glass-card" style={{ display: 'flex', flexDirection: 'column', position: 'relative', overflow: 'hidden' }}>
            
            <h3 style={{ fontSize: '1.25rem' }}>{ex.name}</h3>
            <p style={{ color: 'var(--accent-secondary)', fontWeight: 'bold', marginBottom: '1.5rem' }}>
              {ex.type === 'reps' ? `${ex.target} Reps` : `${ex.target} Seconds`}
            </p>
            
            <div style={{ marginTop: 'auto', display: 'flex', gap: '10px' }}>
              <button className="btn-primary" style={{ flex: 1, padding: '10px', fontSize: '0.9rem' }} onClick={() => alert("Live stream endpoint wiring in progress")}>
                <Play size={16} /> Live
              </button>
              
              <label className="btn-secondary" style={{ flex: 1, padding: '10px', fontSize: '0.9rem', textAlign: 'center', display: 'flex', justifyContent: 'center', gap: '5px', cursor: 'pointer' }}>
                <UploadCloud size={16} /> Upload
                <input type="file" accept="video/*" style={{ display: 'none' }} onChange={(e) => handleUpload(e, ex.name)} />
              </label>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default WorkoutGrid;
