'use client';

import Link from 'next/link';
import { AlertTriangle, Home, Search } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-lg shadow-lg p-8">
        <div className="flex items-center justify-center mb-4">
          <div className="relative">
            <div className="absolute inset-0 bg-yellow-100 rounded-full blur opacity-50"></div>
            <AlertTriangle className="relative w-16 h-16 text-yellow-600" />
          </div>
        </div>

        <h1 className="text-5xl font-bold text-center text-gray-900 mb-2">
          404
        </h1>

        <h2 className="text-2xl font-semibold text-center text-gray-700 mb-4">
          Page Not Found
        </h2>

        <p className="text-gray-600 text-center mb-8">
          The page you're looking for doesn't exist or has been moved. Let's get you back on track.
        </p>

        <div className="space-y-3">
          <Link
            href="/"
            className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors flex items-center justify-center gap-2 font-medium"
          >
            <Home className="w-4 h-4" />
            Go Home
          </Link>

          <Link
            href="/dashboard"
            className="w-full px-4 py-2 bg-gray-200 text-gray-800 rounded-lg hover:bg-gray-300 transition-colors flex items-center justify-center gap-2 font-medium"
          >
            <Search className="w-4 h-4" />
            Go to Dashboard
          </Link>
        </div>

        <div className="mt-8 pt-6 border-t border-gray-200">
          <p className="text-sm text-gray-600 text-center">
            Still having trouble?{' '}
            <a href="mailto:support@ohospital.com" className="text-blue-600 hover:underline">
              Contact support
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}
