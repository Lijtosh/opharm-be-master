'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { LogOut, Settings, User, Store, BarChart3, Users } from 'lucide-react';

export default function ProviderDashboard() {
  const router = useRouter();
  const { user, isLoading, isAuthenticated } = useAuth();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push('/auth/login');
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-100 flex items-center justify-center">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mb-4"></div>
          <p className="text-gray-600 font-medium">Loading your dashboard...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-100">
      <nav className="bg-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-purple-600">Provider Dashboard</h1>
            <p className="text-sm text-gray-600">Welcome, {user?.tenant_name}</p>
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
            <h3 className="text-gray-600 text-sm font-medium mb-2">Active Locations</h3>
            <p className="text-3xl font-bold text-purple-600">3</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Staff Members</h3>
            <p className="text-3xl font-bold text-blue-600">12</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Monthly Revenue</h3>
            <p className="text-3xl font-bold text-green-600">$45.2K</p>
          </div>
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-gray-600 text-sm font-medium mb-2">Transactions</h3>
            <p className="text-3xl font-bold text-orange-600">328</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Store className="w-5 h-5 text-purple-600" />
              Manage Locations
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-purple-200 rounded-lg hover:bg-purple-50 transition font-medium">
                View All Locations
              </button>
              <button className="w-full p-3 text-left border-2 border-purple-200 rounded-lg hover:bg-purple-50 transition font-medium">
                Add New Location
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Users className="w-5 h-5 text-blue-600" />
              Team Management
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition font-medium">
                Manage Staff
              </button>
              <button className="w-full p-3 text-left border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition font-medium">
                Invite Team Members
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-green-600" />
              Analytics
            </h2>
            <div className="space-y-2">
              <button className="w-full p-3 text-left border-2 border-green-200 rounded-lg hover:bg-green-50 transition font-medium">
                View Reports
              </button>
              <button className="w-full p-3 text-left border-2 border-green-200 rounded-lg hover:bg-green-50 transition font-medium">
                Export Data
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
