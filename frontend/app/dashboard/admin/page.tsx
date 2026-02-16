'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { LogOut, Settings, User, BarChart3, Users, Package } from 'lucide-react';

export default function AdminDashboard() {
  const router = useRouter();
  const { user, isLoading, isAuthenticated } = useAuth();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push('/auth/login');
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-gray-600 mb-4"></div>
          <p className="text-gray-600 font-medium">Loading your dashboard...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-slate-100">
      <nav className="bg-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-800">Admin Dashboard</h1>
            <p className="text-sm text-gray-600">Welcome, {user?.email}</p>
          </div>
          <div className="flex gap-4">
            <button className="p-2 hover:bg-gray-100 rounded-lg transition">
              <Settings className="w-5 h-5 text-gray-600" />
            </button>
            <button className="p-2 hover:bg-gray-100 rounded-lg transition">
              <User className="w-5 h-5 text-gray-600" />
            </button>
            <button className="p-2 hover:bg-red-50 rounded-lg transition text-red-600">
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          {/* Stats Cards */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Total Users</h3>
            <p className="text-3xl font-bold text-blue-600">1,234</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Total Transactions</h3>
            <p className="text-3xl font-bold text-green-600">8,567</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">System Health</h3>
            <p className="text-3xl font-bold text-emerald-600">99.9%</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Active Providers</h3>
            <p className="text-3xl font-bold text-purple-600">45</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Users className="w-5 h-5 text-blue-600" />
              User Management
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition font-medium">
                View All Users
              </button>
              <button className="w-full p-3 text-left border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition font-medium">
                Manage Permissions
              </button>
              <button className="w-full p-3 text-left border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition font-medium">
                User Reports
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Package className="w-5 h-5 text-green-600" />
              System Management
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-green-200 rounded-lg hover:bg-green-50 transition font-medium">
                System Configuration
              </button>
              <button className="w-full p-3 text-left border-2 border-green-200 rounded-lg hover:bg-green-50 transition font-medium">
                Database Maintenance
              </button>
              <button className="w-full p-3 text-left border-2 border-green-200 rounded-lg hover:bg-green-50 transition font-medium">
                Logs & Monitoring
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-purple-600" />
              Analytics & Reports
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-purple-200 rounded-lg hover:bg-purple-50 transition font-medium">
                Generate Reports
              </button>
              <button className="w-full p-3 text-left border-2 border-purple-200 rounded-lg hover:bg-purple-50 transition font-medium">
                View Statistics
              </button>
              <button className="w-full p-3 text-left border-2 border-purple-200 rounded-lg hover:bg-purple-50 transition font-medium">
                Export Data
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
