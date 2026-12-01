<!-- ============================================================================
  frontend/src/components/WorkoutTracker.tsx — Workout Logging UI
  ============================================================================ -->

import React, { useState } from 'react';
import { formatISO } from 'date-fns';

interface WorkoutExercise {
  exercise_id: string;
  sets: number;
  reps?: number;
  weight_kg?: number;
  duration_seconds?: number;
}

interface WorkoutFormData {
  started_at: string;
  completed_at?: string;
  duration_minutes?: number;
  intensity: 'low' | 'moderate' | 'high' | 'very_high';
  exercises: WorkoutExercise[];
  notes?: string;
}

export function WorkoutTracker() {
  const [form, setForm] = useState<WorkoutFormData>({
    started_at: formatISO(new Date()),
    intensity: 'moderate',
    exercises: [],
  });

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  const handleAddExercise = () => {
    setForm({
      ...form,
      exercises: [
        ...form.exercises,
        { exercise_id: '', sets: 3, reps: 8 }
      ]
    });
  };

  const handleUpdateExercise = (idx: number, updates: Partial<WorkoutExercise>) => {
    const updated = [...form.exercises];
    updated[idx] = { ...updated[idx], ...updates };
    setForm({ ...form, exercises: updated });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');

    try {
      const response = await fetch('/api/v1/training/workout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify(form)
      });

      if (response.ok) {
        setMessage('✅ Workout logged successfully!');
        setForm({
          started_at: formatISO(new Date()),
          intensity: 'moderate',
          exercises: [],
        });
      } else {
        setMessage('❌ Failed to log workout');
      }
    } catch (error) {
      setMessage('Error: ' + (error as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2>💪 Log Workout</h2>
      
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Start Time</label>
          <input
            type="datetime-local"
            value={form.started_at}
            onChange={(e) => setForm({ ...form, started_at: e.target.value })}
            required
          />
        </div>

        <div className="form-group">
          <label>Duration (minutes)</label>
          <input
            type="number"
            min="1"
            max="480"
            placeholder="45"
            value={form.duration_minutes || ''}
            onChange={(e) => setForm({ ...form, duration_minutes: parseInt(e.target.value) })}
          />
        </div>

        <div className="form-group">
          <label>Intensity</label>
          <select
            value={form.intensity}
            onChange={(e) => setForm({ ...form, intensity: e.target.value as any })}
          >
            <option value="low">Low</option>
            <option value="moderate">Moderate</option>
            <option value="high">High</option>
            <option value="very_high">Very High</option>
          </select>
        </div>

        <div className="form-group">
          <label>Notes</label>
          <textarea
            placeholder="How did the workout feel?"
            value={form.notes || ''}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
          />
        </div>

        <div className="exercises-section">
          <h3>Exercises</h3>
          {form.exercises.map((ex, idx) => (
            <div key={idx} className="exercise-item">
              <input
                type="text"
                placeholder="Exercise ID"
                value={ex.exercise_id}
                onChange={(e) => handleUpdateExercise(idx, { exercise_id: e.target.value })}
              />
              <input
                type="number"
                placeholder="Sets"
                value={ex.sets}
                onChange={(e) => handleUpdateExercise(idx, { sets: parseInt(e.target.value) })}
              />
              <input
                type="number"
                placeholder="Reps"
                value={ex.reps || ''}
                onChange={(e) => handleUpdateExercise(idx, { reps: parseInt(e.target.value) })}
              />
              <input
                type="number"
                placeholder="Weight (kg)"
                value={ex.weight_kg || ''}
                onChange={(e) => handleUpdateExercise(idx, { weight_kg: parseFloat(e.target.value) })}
              />
            </div>
          ))}
          <button type="button" onClick={handleAddExercise} className="btn-secondary">
            + Add Exercise
          </button>
        </div>

        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Logging...' : 'Log Workout'}
        </button>

        {message && <div className="message">{message}</div>}
      </form>
    </div>
  );
}
