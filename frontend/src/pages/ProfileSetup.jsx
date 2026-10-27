import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { User, Loader2 } from 'lucide-react';

const ProfileSetup = () => {
  const [profile, setProfile] = useState({
    gender: 'Male', age: 25, weight: 70, height: 175,
    fitness_goal: 'Fat loss', plan_duration: 1, fitness_level: 'Beginner'
  });
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    api.get('/profile').then(res => {
      if(res.data) setProfile(res.data);
    }).catch(err => console.log('No profile yet'));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMsg('');
    try {
      await api.post('/profile', profile);
      setMsg('Profile updated and workout plan generated!');
    } catch (err) {
      setMsg('Error updating profile');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '600px', margin: '0 auto' }}>
      <h1 className="page-title" style={{ textAlign: 'center' }}>Your Profile</h1>
      <p style={{ textAlign: 'center', marginBottom: '2rem' }}>Configure your goals to get personalized AI workout plans.</p>
      
      <div className="glass-card">
        {msg && <div style={{ background: msg.includes('Error') ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)', color: msg.includes('Error') ? 'var(--danger)' : 'var(--success)', padding: '10px', borderRadius: '8px', marginBottom: '1rem', textAlign:'center' }}>{msg}</div>}
        
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div>
            <label>Gender</label>
            <select className="input-field" value={profile.gender} onChange={e=>setProfile({...profile, gender: e.target.value})}>
              <option>Male</option><option>Female</option><option>Other</option>
            </select>
          </div>
          
          <div style={{ display: 'flex', gap: '15px' }}>
            <div style={{ flex: 1 }}>
              <label>Age</label>
              <input type="number" className="input-field" value={profile.age} onChange={e=>setProfile({...profile, age: parseInt(e.target.value)})} />
            </div>
            <div style={{ flex: 1 }}>
              <label>Weight (kg)</label>
              <input type="number" className="input-field" value={profile.weight} onChange={e=>setProfile({...profile, weight: parseFloat(e.target.value)})} />
            </div>
            <div style={{ flex: 1 }}>
              <label>Height (cm)</label>
              <input type="number" className="input-field" value={profile.height} onChange={e=>setProfile({...profile, height: parseFloat(e.target.value)})} />
            </div>
          </div>

          <div>
            <label>Fitness Goal</label>
            <select className="input-field" value={profile.fitness_goal} onChange={e=>setProfile({...profile, fitness_goal: e.target.value})}>
              <option>Fat loss</option><option>General fitness</option><option>Flexibility</option>
            </select>
          </div>

          <div>
            <label>Fitness Level</label>
            <select className="input-field" value={profile.fitness_level} onChange={e=>setProfile({...profile, fitness_level: e.target.value})}>
              <option>Beginner</option><option>Intermediate</option><option>Advanced</option>
            </select>
          </div>

          <button type="submit" className="btn-primary" style={{ marginTop: '1rem', padding: '15px' }} disabled={loading}>
            {loading ? <Loader2 className="spinning" size={20} /> : 'Save Profile & Generate Plan'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default ProfileSetup;
