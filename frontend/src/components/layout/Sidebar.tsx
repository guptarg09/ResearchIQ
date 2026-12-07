import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Home,
  Folder,
  FileText,
  Search,
  Sparkles,
  Share2,
  StickyNote,
  Settings,
  Plus,
  X,
} from 'lucide-react';
import { useProjects } from '../../features/projects/hooks';
import { cn } from '../../lib/utils';

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

interface NavItem {
  label: string;
  path: string;
  icon: React.ComponentType<{ className?: string }>;
}

const mainNavItems: NavItem[] = [
  { label: 'Home', path: '/', icon: Home },
  { label: 'Projects', path: '/projects', icon: Folder },
  { label: 'Papers', path: '/papers', icon: FileText },
  { label: 'Search', path: '/search', icon: Search },
  { label: 'AI Research', path: '/ai-research', icon: Sparkles },
  { label: 'Knowledge Graph', path: '/knowledge-graph', icon: Share2 },
  { label: 'Notes', path: '/notes', icon: StickyNote },
];

const projectDotColors = [
  'bg-[#2563EB]',
  'bg-[#16A34A]',
  'bg-[#0D9488]',
  'bg-[#EA580C]',
  'bg-[#9333EA]',
];

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen, onCloseMobile }) => {
  const { data: projects } = useProjects();
  const sidebarContent = (
    <div className="flex flex-col h-full bg-white border-r border-[#E2E8F0] select-none">
      {/* Brand Header */}
      <div className="h-16 px-5 flex items-center justify-between border-b border-[#E2E8F0]/60 shrink-0">
        <NavLink to="/" className="flex items-center gap-2.5" onClick={onCloseMobile}>
          <div className="w-8 h-8 rounded-[8px] bg-[#172554] flex items-center justify-center text-white shadow-xs">
            <svg
              className="w-5 h-5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z" />
              <path d="M6 6h10" />
              <path d="M6 10h10" />
            </svg>
          </div>
          <span className="font-bold text-lg text-[#0F172A] tracking-tight">ResearchIQ</span>
        </NavLink>

        {/* Mobile close button */}
        <button
          type="button"
          onClick={onCloseMobile}
          className="lg:hidden p-1.5 rounded-[8px] text-[#64748B] hover:text-[#0F172A] hover:bg-[#F1F5F9] transition-colors"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation Scrollable Body */}
      <div className="flex-1 overflow-y-auto py-4 px-3 flex flex-col gap-6">
        {/* Main Nav Items */}
        <nav className="flex flex-col gap-1">
          {mainNavItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                onClick={onCloseMobile}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2 text-sm rounded-[10px] transition-colors font-medium',
                    isActive
                      ? 'bg-[#EEF2FF] text-[#4F46E5] font-semibold'
                      : 'text-[#64748B] hover:text-[#0F172A] hover:bg-[#F8FAFC]'
                  )
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* Recent Projects Section */}
        <div className="flex flex-col gap-2 pt-2 border-t border-[#F1F5F9]">
          <div className="flex items-center justify-between px-3 text-xs font-semibold text-[#64748B]">
            <span>Recent Projects</span>
            <NavLink
              to="/projects"
              onClick={onCloseMobile}
              className="p-1 rounded text-[#64748B] hover:text-[#0F172A] hover:bg-[#F1F5F9] transition-colors"
              title="Add or view all projects"
            >
              <Plus className="w-3.5 h-3.5" />
            </NavLink>
          </div>

          <div className="flex flex-col gap-0.5">
            {projects && projects.length > 0 ? (
              projects.slice(0, 5).map((project, idx) => (
                <NavLink
                  key={project.id}
                  to={`/projects?id=${project.id}`}
                  onClick={onCloseMobile}
                  className="flex items-center gap-2.5 px-3 py-1.5 text-xs text-[#0F172A] hover:bg-[#F8FAFC] rounded-[8px] transition-colors"
                >
                  <span
                    className={cn(
                      'w-2 h-2 rounded-full shrink-0',
                      projectDotColors[idx % projectDotColors.length]
                    )}
                  />
                  <span className="truncate">{project.name}</span>
                </NavLink>
              ))
            ) : (
              <span className="px-3 py-1 text-2xs text-[#94A3B8] italic">No projects yet</span>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Section (Storage & Settings) */}
      <div className="p-3 border-t border-[#E2E8F0]/80 flex flex-col gap-3 shrink-0 bg-white">
        {/* Storage Widget */}
        <div className="p-3 bg-[#F8FAFC] border border-[#E2E8F0] rounded-[10px] flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-[#0F172A] font-semibold">Storage</span>
            <span className="text-[#64748B] text-[11px]">2.4 GB / 10 GB</span>
          </div>
          <div className="w-full h-1.5 bg-[#E2E8F0] rounded-full overflow-hidden">
            <div
              className="bg-[#818CF8] h-full rounded-full transition-all duration-300"
              style={{ width: '24%' }}
            />
          </div>
        </div>

        {/* Settings Navigation */}
        <NavLink
          to="/settings"
          onClick={onCloseMobile}
          className={({ isActive }) =>
            cn(
              'flex items-center gap-3 px-3 py-2 text-sm rounded-[10px] transition-colors font-medium',
              isActive
                ? 'bg-[#EEF2FF] text-[#4F46E5] font-semibold'
                : 'text-[#64748B] hover:text-[#0F172A] hover:bg-[#F8FAFC]'
            )
          }
        >
          <Settings className="w-4 h-4 shrink-0" />
          <span>Settings</span>
        </NavLink>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:shrink-0 lg:h-screen lg:sticky lg:top-0">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-[#0F172A]/30 backdrop-blur-xs transition-opacity"
            onClick={onCloseMobile}
            aria-hidden="true"
          />

          {/* Drawer container */}
          <div className="fixed inset-y-0 left-0 w-64 max-w-full z-50 shadow-2xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
};

