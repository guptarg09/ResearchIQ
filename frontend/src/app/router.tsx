import { createBrowserRouter, Navigate } from 'react-router-dom';
import { LoginPage } from '../pages/auth/LoginPage';
import { SignupPage } from '../pages/auth/SignupPage';
import { ProtectedRoute } from '../components/auth/ProtectedRoute';
import { PublicOnlyRoute } from '../components/auth/PublicOnlyRoute';
import { AppLayout } from '../components/layout/AppLayout';
import { HomeShellView } from '../components/layout/HomeShellView';
import { ProjectsPage } from '../pages/projects/ProjectsPage';
import { DocumentsPage } from '../pages/documents/DocumentsPage';
import { DocumentDetailPage } from '../pages/documents/DocumentDetailPage';
import { SearchPage } from '../pages/search/SearchPage';
import { PlaceholderView } from '../components/layout/PlaceholderView';
import { StickyNote } from 'lucide-react';
import { AIResearchPage } from '../pages/ai-research/AIResearchPage';
import { KnowledgeGraphPage } from '../pages/knowledge-graph/KnowledgeGraphPage';
import { SettingsPage } from '../pages/settings/SettingsPage';

export const router = createBrowserRouter([
  {
    path: '/login',
    element: (
      <PublicOnlyRoute>
        <LoginPage />
      </PublicOnlyRoute>
    ),
  },
  {
    path: '/signup',
    element: (
      <PublicOnlyRoute>
        <SignupPage />
      </PublicOnlyRoute>
    ),
  },
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <HomeShellView />,
      },
      {
        path: 'projects',
        element: <ProjectsPage />,
      },
      {
        path: 'papers',
        element: <DocumentsPage />,
      },
      {
        path: 'documents/:documentId',
        element: <DocumentDetailPage />,
      },
      {
        path: 'projects/:projectId/documents/:documentId',
        element: <DocumentDetailPage />,
      },
      {
        path: 'search',
        element: <SearchPage />,
      },
      {
        path: 'ai-research',
        element: <AIResearchPage />,
      },
      {
        path: 'knowledge-graph',
        element: <KnowledgeGraphPage />,
      },
      {
        path: 'notes',
        element: (
          <PlaceholderView
            title="Notes"
            description="Structured research notes explorer and synthesis notebooks."
            icon={StickyNote}
            badgeLabel="Upcoming Milestone"
          />
        ),
      },
      {
        path: 'settings',
        element: <SettingsPage />,
      },
    ],
  },
  {
    path: '*',
    element: <Navigate to="/" replace />,
  },
]);
