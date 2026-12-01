import React, { useState, useEffect } from 'react';

interface TrainingPlan {
  id: string;
  name: string;
  description?: string;
  plan_type: string;
  difficulty: string;
  duration_days: number;
  is_active: boolean;
}

interface PlanDay {
  day_number: number;
  focus?: string;
  is_rest_day: boolean;
  exercises: { exercise_id: string; sets: number; reps?: number }[];
}

export function TrainingPlanSelector() {
  const [plans, setPlans] = useState<TrainingPlan[]>([]);
  const [prebuilt, setPrebuilt] = useState<TrainingPlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [activePlan, setActivePlan] = useState<TrainingPlan | null>(null);

  useEffect(() => {
    fetchPlans();
  }, []);

  const fetchPlans = async () => {
    try {
      const userResponse = await fetch('/api/v1/training/plans', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
      });
      if (userResponse.ok) {
        const data = await userResponse.json();
        setPlans(data.plans);
        const active = data.plans.find((p: TrainingPlan) => p.is_active);
        setActivePlan(active || null);
      }

      const prebuiltResponse = await fetch('/api/v1/training/plans/prebuilt', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
      });
      if (prebuiltResponse.ok) {
        const data = await prebuiltResponse.json();
        setPrebuilt(data.plans);
      }
    } catch (error) {
      console.error('Failed to fetch plans:', error);
    } finally {
      setLoading(false);
    }
  };

  const activatePlan = async (planId: string) => {
    try {
      const response = await fetch(`/api/v1/training/plan/${planId}/activate`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
      });
      if (response.ok) {
        await fetchPlans();
        alert('Plan activated!');
      }
    } catch (error) {
      console.error('Failed to activate plan:', error);
    }
  };

  if (loading) return <div>Loading...</div>;

  return (
    <div className="card">
      <h2>📋 Training Plans</h2>

      {activePlan && (
        <div className="active-plan">
          <h3>✅ Active Plan</h3>
          <div className="plan-details">
            <h4>{activePlan.name}</h4>
            <p>{activePlan.description}</p>
            <div className="plan-meta">
              <span>Type: {activePlan.plan_type}</span>
              <span>Difficulty: {activePlan.difficulty}</span>
              <span>Duration: {activePlan.duration_days} days</span>
            </div>
          </div>
        </div>
      )}

      <div className="plans-grid">
        <h3>Your Plans</h3>
        {plans.length === 0 ? (
          <p>No custom plans yet. Browse pre-built plans below.</p>
        ) : (
          plans.map(plan => (
            <div key={plan.id} className="plan-card">
              <h4>{plan.name}</h4>
              <p>{plan.description}</p>
              <div className="plan-info">
                <span>{plan.difficulty}</span>
                <span>{plan.duration_days} days</span>
              </div>
              {!plan.is_active && (
                <button onClick={() => activatePlan(plan.id)} className="btn-secondary">
                  Activate
                </button>
              )}
            </div>
          ))
        )}
      </div>

      <div className="prebuilt-plans">
        <h3>Pre-built Plans</h3>
        <div className="plans-grid">
          {prebuilt.map(plan => (
            <div key={plan.id} className="plan-card prebuilt">
              <h4>{plan.name}</h4>
              <p>{plan.description}</p>
              <div className="plan-info">
                <span>{plan.difficulty}</span>
                <span>{plan.duration_days} days</span>
              </div>
              <button onClick={() => activatePlan(plan.id)} className="btn-primary">
                Start Plan
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
