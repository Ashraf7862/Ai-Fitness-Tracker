import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { Flame, Calendar, Target, Activity } from 'lucide-react';
import { Link } from 'react-router-dom';

const Dashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const res = await api.get('/dashboard');
        setData(res.data);
      } catch (error) {
        console.error("Dashboard error", error);
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, []);

  if (loading) return <div style={{ textAlign: 'center', marginTop: '5rem' }}><Activity className="spinning" size={40} /></div>;

  return (
    <div>
      <h1 className="page-title">Dashboard</h1>
      <p style={{ marginBottom: '2rem' }}>Track your fitness progress and daily goals.</p>
      
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '2rem' }}>
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{ background: 'rgba(239, 68, 68, 0.2)', padding: '16px', borderRadius: '50%' }}>
            <Flame color="var(--danger)" size={32} />
          </div>
          <div>
            <h3 style={{ fontSize: '2rem', margin: 0 }}>{data?.streak || 0}</h3>
            <p style={{ margin: 0 }}>Day Streak</p>
          </div>
        </div>
        
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{ background: 'rgba(245, 158, 11, 0.2)', padding: '16px', borderRadius: '50%' }}>
            <Target color="#f59e0b" size={32} />
          </div>
          <div>
            <h3 style={{ fontSize: '2rem', margin: 0 }}>{data?.calories_burned || 0}</h3>
            <p style={{ margin: 0 }}>Calories Burned</p>
          </div>
        </div>
        
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{ background: 'rgba(16, 185, 129, 0.2)', padding: '16px', borderRadius: '50%' }}>
            <Calendar color="var(--success)" size={32} />
          </div>
          <div>
            <h3 style={{ fontSize: '2rem', margin: 0 }}>{data?.total_workouts || 0}</h3>
            <p style={{ margin: 0 }}>Total Workouts</p>
          </div>
        </div>
      </div>
      
      <div className="glass-card" style={{ textAlign: 'center', padding: '3rem' }}>
        <h2 style={{ marginBottom: '1rem' }}>Ready for today's challenge?</h2>
        <p style={{ marginBottom: '2rem' }}>Jump into your daily plan and keep the streak alive.</p>
        <Link to="/workout" className="btn-primary" style={{ textDecoration: 'none' }}>Start Today's Workout</Link>
      </div>
    </div>
  );
};

export default Dashboard;
