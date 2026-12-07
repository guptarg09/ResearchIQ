import React from 'react';
import { Card } from '../ui/Card';
import { Badge } from '../ui/Badge';
import { LucideIcon } from 'lucide-react';

interface PlaceholderViewProps {
  title: string;
  description: string;
  icon: LucideIcon;
  badgeLabel?: string;
}

export const PlaceholderView: React.FC<PlaceholderViewProps> = ({
  title,
  description,
  icon: Icon,
  badgeLabel = 'Upcoming Milestone',
}) => {
  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5">
          <h1 className="text-2xl font-bold tracking-tight text-[#0F172A]">{title}</h1>
          <Badge variant="neutral" size="sm">
            {badgeLabel}
          </Badge>
        </div>
        <p className="text-sm text-[#64748B]">{description}</p>
      </div>

      <Card className="flex flex-col items-center justify-center p-12 text-center border-dashed border-[#CBD5E1]">
        <div className="w-12 h-12 rounded-[12px] bg-[#F1F5F9] text-[#4F46E5] flex items-center justify-center mb-3">
          <Icon className="w-6 h-6" />
        </div>
        <h2 className="text-base font-semibold text-[#0F172A] mb-1">{title} View</h2>
        <p className="text-xs text-[#64748B] max-w-md leading-relaxed">
          The navigation route for <strong className="text-[#0F172A]">{title}</strong> is
          properly mounted within the application shell. Business features and interactive
          workspaces will be implemented in their respective roadmap milestones.
        </p>
      </Card>
    </div>
  );
};

