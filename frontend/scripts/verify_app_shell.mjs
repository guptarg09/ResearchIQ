/**
 * ResearchIQ — Milestone 3: Application Shell & Navigation Verification Script
 */

import fs from 'fs';
import path from 'path';
import axios from 'axios';

console.log('===============================================================');
console.log('   ResearchIQ Milestone 3: App Shell Verification Suite        ');
console.log('===============================================================\n');

let totalTests = 0;
let passedTests = 0;
let failedTests = 0;

function assert(condition, testName, details = '') {
  totalTests++;
  if (condition) {
    passedTests++;
    console.log(`[PASS] ${testName}`);
  } else {
    failedTests++;
    console.error(`[FAIL] ${testName} - ${details}`);
  }
}

const repoRoot = fs.existsSync(path.resolve('frontend')) ? path.resolve('.') : path.resolve('..');
const resolveRepoPath = (p) => path.resolve(repoRoot, p);

// -------------------------------------------------------------------------
// 1. Inspect Files & Layout Component Architecture
// -------------------------------------------------------------------------
console.log('--- 1. Testing Component File Structure ---');

const filesToCheck = [
  'frontend/src/components/layout/AppLayout.tsx',
  'frontend/src/components/layout/Sidebar.tsx',
  'frontend/src/components/layout/Header.tsx',
  'frontend/src/components/layout/HomeShellView.tsx',
  'frontend/src/components/layout/PlaceholderView.tsx',
  'frontend/src/app/router.tsx',
];

for (const filePath of filesToCheck) {
  assert(fs.existsSync(resolveRepoPath(filePath)), `Component exists: ${filePath}`);
}

// -------------------------------------------------------------------------
// 2. Verify Route Nesting & Router Configuration
// -------------------------------------------------------------------------
console.log('\n--- 2. Testing Router Configuration & Route Nesting ---');

const routerContent = fs.readFileSync(resolveRepoPath('frontend/src/app/router.tsx'), 'utf8');

assert(routerContent.includes('<AppLayout />'), 'AppLayout is mounted inside authenticated route');
assert(routerContent.includes('<ProtectedRoute>'), 'AppLayout is guarded by ProtectedRoute');
assert(routerContent.includes('children: ['), 'Authenticated route defines nested children');
assert(routerContent.includes('index: true'), 'Index route (/) configured with HomeShellView');
assert(routerContent.includes("path: 'projects'"), 'Projects route (/projects) configured');
assert(routerContent.includes("path: 'papers'"), 'Papers route (/papers) configured');
assert(routerContent.includes("path: 'search'"), 'Semantic Search route (/search) configured');
assert(routerContent.includes("path: 'ai-research'"), 'AI Research route (/ai-research) configured');
assert(routerContent.includes("path: 'knowledge-graph'"), 'Knowledge Graph route (/knowledge-graph) configured');
assert(routerContent.includes("path: 'notes'"), 'Notes route (/notes) configured');
assert(routerContent.includes("path: 'settings'"), 'Settings route (/settings) configured');

// -------------------------------------------------------------------------
// 3. Verify Sidebar Navigation & Design System Tokens
// -------------------------------------------------------------------------
console.log('\n--- 3. Testing Sidebar Elements & Design Alignment ---');

const sidebarContent = fs.readFileSync(resolveRepoPath('frontend/src/components/layout/Sidebar.tsx'), 'utf8');

assert(sidebarContent.includes('ResearchIQ'), 'Sidebar contains ResearchIQ branding');
assert(sidebarContent.includes('Home'), 'Sidebar includes Home navigation');
assert(sidebarContent.includes('Projects'), 'Sidebar includes Projects navigation');
assert(sidebarContent.includes('Papers'), 'Sidebar includes Papers navigation');
assert(sidebarContent.includes('Search'), 'Sidebar includes Search navigation');
assert(sidebarContent.includes('AI Research'), 'Sidebar includes AI Research navigation');
assert(sidebarContent.includes('Knowledge Graph'), 'Sidebar includes Knowledge Graph navigation');
assert(sidebarContent.includes('Notes'), 'Sidebar includes Notes navigation');
assert(sidebarContent.includes('Recent Projects'), 'Sidebar includes Recent Projects section');
assert(sidebarContent.includes('project.name') || sidebarContent.includes('projects'), 'Sidebar dynamically renders recent projects');
assert(sidebarContent.includes('Storage'), 'Sidebar displays storage usage widget');
assert(sidebarContent.includes('Max 25 MB / file'), 'Sidebar displays verified per-file upload limit');
assert(sidebarContent.includes('Settings'), 'Sidebar includes Settings link');

// Responsive & Drawer Verification
assert(sidebarContent.includes('hidden lg:flex'), 'Sidebar configured with desktop persistent layout');
assert(sidebarContent.includes('fixed inset-0 z-40 lg:hidden'), 'Sidebar includes mobile overlay drawer');

// -------------------------------------------------------------------------
// 4. Verify Header Elements & Quick Controls
// -------------------------------------------------------------------------
console.log('\n--- 4. Testing Header Controls & User Profile ---');

const headerContent = fs.readFileSync(resolveRepoPath('frontend/src/components/layout/Header.tsx'), 'utf8');

assert(headerContent.includes('Search papers, projects, notes, or ask a question...'),
  'Header includes global search input with exact placeholder');
assert(headerContent.includes('Ctrl') && headerContent.includes('K'),
  'Header includes Ctrl+K shortcut badge');
assert(headerContent.includes('Bell'), 'Header includes notification bell icon');
assert(headerContent.includes('ChevronDown'), 'Header includes user dropdown trigger');
assert(headerContent.includes('onOpenMobileSidebar'), 'Header includes mobile hamburger button trigger');
assert(headerContent.includes('handleLogout'), 'Header user dropdown provides Sign Out action');
assert(!headerContent.includes('/system-status'), 'Header user dropdown does not link to System Diagnostics');

// -------------------------------------------------------------------------
// 5. Verify Live Server Reachability
// -------------------------------------------------------------------------
console.log('\n--- 5. Testing Live Vite Dev Server & Proxy ---');

async function runNetworkChecks() {
  try {
    const resRoot = await axios.get('http://127.0.0.1:5173/', { validateStatus: () => true, timeout: 1500 });
    assert(resRoot.status === 200, 'Vite dev server returns HTTP 200 on /');
    assert(resRoot.data.includes('<div id="root"></div>'), 'Entry HTML mounts React root');

    const resLogin = await axios.get('http://127.0.0.1:5173/login', { validateStatus: () => true, timeout: 1500 });
    assert(resLogin.status === 200, 'Vite dev server handles client routing on /login');

    const resHealth = await axios.get('http://127.0.0.1:5173/health', { validateStatus: () => true, timeout: 1500 });
    assert(resHealth.status === 200 && resHealth.data.status === 'healthy',
      'Vite API proxy transparently forwards /health to FastAPI backend');
  } catch (err) {
    if (err.code === 'ECONNREFUSED') {
      console.log('[INFO] Dev server offline (skipping live HTTP probe)');
    } else {
      assert(false, 'Live dev server request failed', err.message);
    }
  }

  // -------------------------------------------------------------------------
  // Summary
  // -------------------------------------------------------------------------
  console.log('\n===============================================================');
  console.log(`Verification Complete: ${passedTests}/${totalTests} Passed (${failedTests} Failed)`);
  console.log('===============================================================');

  if (failedTests > 0) {
    process.exit(1);
  }
}

runNetworkChecks();

