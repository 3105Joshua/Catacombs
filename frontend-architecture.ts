// Frontend Architecture - React + TypeScript + Tailwind

// package.json
{
  "name": "life-gamification-frontend",
  "version": "0.1.0",
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.8.1",
    "react-query": "^3.39.3",
    "axios": "^1.3.4",
    "date-fns": "^2.29.3",
    "react-hook-form": "^7.43.5",
    "@headlessui/react": "^1.7.13",
    "@heroicons/react": "^2.0.16",
    "zustand": "^4.3.6",
    "react-hot-toast": "^2.4.0"
  },
  "devDependencies": {
    "@types/react": "^18.0.28",
    "@types/react-dom": "^18.0.11",
    "typescript": "^4.9.5",
    "tailwindcss": "^3.2.7",
    "autoprefixer": "^10.4.14",
    "postcss": "^8.4.21"
  }
}

// src/types/index.ts
export interface User {
  id: number;
  username: string;
  email: string;
  created_at: string;
}

export interface Task {
  id: number;
  title: string;
  description?: string;
  prefix_tag?: string;
  due_date?: string;
  point_value: number;
  is_completed: boolean;
  task_type: 'daily' | 'weekly' | 'monthly' | 'long_term';
  created_at: string;
  completed_at?: string;
  user_id: number;
}

export interface Cat {
  id: number;
  name: string;
  cat_class: 'mage' | 'healer' | 'warrior' | 'assassin';
  level: number;
  experience: number;
  rarity: 'common' | 'uncommon' | 'rare' | 'legendary' | 'meow';
  health: number;
  max_health: number;
  mp: number;
  max_mp: number;
  physical_attack: number;
  magic_attack: number;
  speed: number;
  luck: number;
  physical_resistance: number;
  magic_resistance: number;
  equipment: Record<string, any>;
  abilities: string[];
  is_in_party: boolean;
  party_position?: number;
  user_id: number;
}

export interface BattleResult {
  id: number;
  dungeon_level: number;
  battle_date: string;
  victory: boolean;
  party_data: Cat[];
  enemy_data: any[];
  battle_log: any[];
  experience_gained: number;
  currency_gained: number;
  items_dropped: any[];
  task_buffs: Record<string, number>;
}

export interface DungeonProgress {
  current_level: number;
  highest_level: number;
  total_victories: number;
  hall_of_fame: boolean;
}

// src/hooks/useAuth.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (user: User, token: string) => void;
  logout: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      login: (user, token) => 
        set({ user, token, isAuthenticated: true }),
      logout: () => 
        set({ user: null, token: null, isAuthenticated: false }),
    }),
    {
      name: 'auth-storage',
    }
  )
);

// src/services/api.ts
import axios from 'axios';
import { useAuth } from '../hooks/useAuth';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Create axios instance
export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = useAuth.getState().token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuth.getState().logout();
    }
    return Promise.reject(error);
  }
);

// Task API functions
export const taskApi = {
  getTasks: (params?: { 
    task_type?: string; 
    prefix_tag?: string; 
    due_date?: string; 
  }) => api.get('/api/tasks', { params }),
  
  createTask: (task: Omit<Task, 'id' | 'created_at' | 'user_id' | 'completed_at'>) => 
    api.post('/api/tasks', task),
  
  updateTask: (taskId: number, updates: Partial<Task>) => 
    api.put(`/api/tasks/${taskId}`, updates),
  
  deleteTask: (taskId: number) => 
    api.delete(`/api/tasks/${taskId}`)
};

// Cat API functions
export const catApi = {
  getCats: () => api.get('/api/cats'),
  createCat: (cat: Omit<Cat, 'id' | 'level' | 'experience' | 'user_id' | 'health' | 'max_health' | 'mp' | 'max_mp' | 'physical_attack' | 'magic_attack' | 'speed' | 'luck' | 'physical_resistance' | 'magic_resistance' | 'equipment' | 'abilities' | 'is_in_party'>) => 
    api.post('/api/cats', cat),
  updateCatParty: (catIds: number[]) => 
    api.put('/api/cats/party', { cat_ids: catIds })
};

// Battle API functions
export const battleApi = {
  getBattleHistory: () => api.get('/api/battles/history'),
  getDungeonProgress: () => api.get('/api/battles/progress'),
  getLatestBattle: () => api.get('/api/battles/latest')
};

// src/components/TaskManager/TaskGrid.tsx
import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { format, startOfWeek, addDays } from 'date-fns';
import { taskApi } from '../../services/api';
import { Task } from '../../types';
import TaskCard from './TaskCard';
import AddTaskModal from './AddTaskModal';

const TaskGrid: React.FC = () => {
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const queryClient = useQueryClient();

  const { data: tasks = [], isLoading } = useQuery(
    ['tasks', format(selectedDate, 'yyyy-MM-dd')],
    () => taskApi.getTasks({ due_date: format(selectedDate, 'yyyy-MM-dd') })
  );

  const updateTaskMutation = useMutation(
    ({ taskId, updates }: { taskId: number; updates: Partial<Task> }) =>
      taskApi.updateTask(taskId, updates),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['tasks']);
      },
    }
  );

  const weekStart = startOfWeek(selectedDate);
  const weekDays = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));

  const handleTaskComplete = (taskId: number, completed: boolean) => {
    updateTaskMutation.mutate({
      taskId,
      updates: { 
        is_completed: completed,
        completed_at: completed ? new Date().toISOString() : undefined
      }
    });
  };

  if (isLoading) {
    return <div className="animate-pulse">Loading tasks...</div>;
  }

  return (
    <div className="bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900 min-h-screen p-6">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-4xl font-bold text-white pixel-font">
          📅 Quest Board
        </h1>
        <button
          onClick={() => setIsAddModalOpen(true)}
          className="bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg
                     transition-all duration-200 transform hover:scale-105 pixel-font"
        >
          ➕ New Quest
        </button>
      </div>

      {/* Week Grid */}
      <div className="grid grid-cols-7 gap-4">
        {weekDays.map((day, index) => {
          const dayTasks = tasks.filter((task: Task) => 
            task.due_date === format(day, 'yyyy-MM-dd')
          );
          const