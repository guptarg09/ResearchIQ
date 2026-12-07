import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/useAuth';
import { useProjects } from '../../features/projects/hooks';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import {
  Settings,
  User,
  Database,
  HardDrive,
  LogOut,
  Cpu,
} from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { data: projects } = useProjects();

  const handleLogout = async () => {
    if (window.confirm('Are you sure you want to sign out of ResearchIQ?')) {
      await logout();
      navigate('/login');
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
          <Settings className="w-6 h-6 text-indigo-600" />
          <span>Workspace Settings</span>
        </h1>
        <p className="text-sm text-slate-500">
          Manage your account profile, vector storage preferences, and system diagnostics.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Account Profile Card */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
            <User className="w-4 h-4" />
            <span>Researcher Profile</span>
          </div>

          <div className="space-y-3">
            <div className="space-y-0.5">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Email Address</span>
              <p className="text-sm font-semibold text-slate-900">{user?.email || 'N/A'}</p>
            </div>

            <div className="space-y-0.5">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Local User ID</span>
              <p className="text-sm font-mono text-slate-700">{user?.localUser?.id ?? 'Resolving...'}</p>
            </div>

            <div className="space-y-0.5">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Supabase Identity UUID</span>
              <p className="text-xs font-mono text-slate-500 break-all">{user?.id || 'N/A'}</p>
            </div>

            <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
              <span className="text-xs text-slate-500">Account Authentication</span>
              <Badge variant="success" size="sm">
                ES256 Verified
              </Badge>
            </div>
          </div>
        </div>

        {/* Workspace Storage & Hardware */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
            <HardDrive className="w-4 h-4" />
            <span>Workspace & Storage</span>
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-600">Active Research Projects</span>
              <span className="font-bold text-slate-900">{projects?.length ?? 0}</span>
            </div>

            <div className="space-y-1.5 pt-1">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-500">Storage Quota</span>
                <span className="font-mono text-slate-700 font-semibold">2.4 GB / 10 GB (24%)</span>
              </div>
              <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="bg-indigo-500 h-full rounded-full" style={{ width: '24%' }} />
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-500 flex items-center gap-1">
                  <Cpu className="w-3.5 h-3.5 text-indigo-500" /> Embedding Model
                </span>
                <span className="font-mono text-slate-700">BAAI / bge-m3</span>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-500 flex items-center gap-1">
                  <Database className="w-3.5 h-3.5 text-indigo-500" /> Vector Dimension
                </span>
                <span className="font-mono text-slate-700">1024 floats (pgvector)</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Session Actions Card */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-0.5">
          <h3 className="text-sm font-bold text-slate-900">Account Session</h3>
          <p className="text-xs text-slate-500">
            Sign out of your active ResearchIQ session on this device.
          </p>
        </div>

        <Button
          variant="danger"
          size="sm"
          onClick={handleLogout}
          className="gap-1.5 self-start sm:self-auto"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Sign Out</span>
        </Button>
      </div>
    </div>
  );
};
