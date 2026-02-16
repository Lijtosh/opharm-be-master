import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'OHospital - Healthcare Management Platform',
  description: 'Comprehensive healthcare management system for hospitals, clinics, and healthcare providers',
  keywords: 'healthcare, hospital management, medical records, patient management',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="flex flex-col min-h-screen">
          <main className="flex-1">{children}</main>
          <footer className="bg-gray-900 text-gray-300 border-t border-gray-800">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
                {/* Brand */}
                <div>
                  <h3 className="text-white font-bold text-lg mb-4">OHospital</h3>
                  <p className="text-sm text-gray-400">
                    Comprehensive healthcare management platform for modern healthcare providers.
                  </p>
                </div>

                {/* Product */}
                <div>
                  <h4 className="text-white font-semibold mb-4">Product</h4>
                  <ul className="space-y-2 text-sm">
                    <li>
                      <a href="#features" className="text-gray-400 hover:text-white transition">
                        Features
                      </a>
                    </li>
                    <li>
                      <a href="#pricing" className="text-gray-400 hover:text-white transition">
                        Pricing
                      </a>
                    </li>
                    <li>
                      <a href="#security" className="text-gray-400 hover:text-white transition">
                        Security
                      </a>
                    </li>
                    <li>
                      <a href="#roadmap" className="text-gray-400 hover:text-white transition">
                        Roadmap
                      </a>
                    </li>
                  </ul>
                </div>

                {/* Company */}
                <div>
                  <h4 className="text-white font-semibold mb-4">Company</h4>
                  <ul className="space-y-2 text-sm">
                    <li>
                      <a href="https://ohospital.com" target="_blank" rel="noopener noreferrer" className="text-gray-400 hover:text-white transition">
                        About Us
                      </a>
                    </li>
                    <li>
                      <a href="#blog" className="text-gray-400 hover:text-white transition">
                        Blog
                      </a>
                    </li>
                    <li>
                      <a href="#careers" className="text-gray-400 hover:text-white transition">
                        Careers
                      </a>
                    </li>
                    <li>
                      <a href="#contact" className="text-gray-400 hover:text-white transition">
                        Contact
                      </a>
                    </li>
                  </ul>
                </div>

                {/* Resources */}
                <div>
                  <h4 className="text-white font-semibold mb-4">Resources</h4>
                  <ul className="space-y-2 text-sm">
                    <li>
                      <a href="https://docs.ohospital.com" target="_blank" rel="noopener noreferrer" className="text-gray-400 hover:text-white transition">
                        Documentation
                      </a>
                    </li>
                    <li>
                      <a href="https://api.ohospital.com" target="_blank" rel="noopener noreferrer" className="text-gray-400 hover:text-white transition">
                        API Reference
                      </a>
                    </li>
                    <li>
                      <a href="#support" className="text-gray-400 hover:text-white transition">
                        Support
                      </a>
                    </li>
                    <li>
                      <a href="#faq" className="text-gray-400 hover:text-white transition">
                        FAQ
                      </a>
                    </li>
                  </ul>
                </div>
              </div>

              {/* Media & Social Links */}
              <div className="border-t border-gray-800 pt-8 mb-8">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
                  {/* OHospital Web */}
                  <div>
                    <h5 className="text-white font-semibold mb-3 flex items-center gap-2">
                      <span className="inline-block w-2 h-2 bg-blue-500 rounded-full"></span>
                      OHospital Web
                    </h5>
                    <p className="text-sm text-gray-400 mb-2">Main healthcare platform</p>
                    <a
                      href="https://ohospital.com"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 text-blue-400 hover:text-blue-300 transition text-sm font-medium"
                    >
                      Visit →
                    </a>
                  </div>

                  {/* Auth Portal */}
                  <div>
                    <h5 className="text-white font-semibold mb-3 flex items-center gap-2">
                      <span className="inline-block w-2 h-2 bg-green-500 rounded-full"></span>
                      Authentication Portal
                    </h5>
                    <p className="text-sm text-gray-400 mb-2">User authentication & registration</p>
                    <a
                      href="https://auth.ohospital.com"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 text-green-400 hover:text-green-300 transition text-sm font-medium"
                    >
                      Visit →
                    </a>
                  </div>

                  {/* Provider Portal */}
                  <div>
                    <h5 className="text-white font-semibold mb-3 flex items-center gap-2">
                      <span className="inline-block w-2 h-2 bg-purple-500 rounded-full"></span>
                      Provider Portal
                    </h5>
                    <p className="text-sm text-gray-400 mb-2">Provider & agent management</p>
                    <a
                      href="https://provider.ohospital.com"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 text-purple-400 hover:text-purple-300 transition text-sm font-medium"
                    >
                      Visit →
                    </a>
                  </div>
                </div>
              </div>

              {/* Social & Legal */}
              <div className="border-t border-gray-800 pt-8">
                <div className="flex flex-col md:flex-row justify-between items-center gap-6">
                  <div className="flex gap-6">
                    <a
                      href="https://twitter.com/ohospital"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 hover:text-white transition"
                      title="Follow us on Twitter"
                    >
                      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M23 3a10.9 10.9 0 01-3.14 1.53 4.48 4.48 0 00-7.86 3v1A10.66 10.66 0 013 4s-4 9 5 13a11.64 11.64 0 01-7 2s9 5 20 5a9.5 9.5 0 00-9-5.5c4.75 2.25 7-7 7-7a10.6 10.6 0 01-3 1" />
                      </svg>
                    </a>
                    <a
                      href="https://linkedin.com/company/ohospital"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 hover:text-white transition"
                      title="Connect on LinkedIn"
                    >
                      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M16 8a6 6 0 016 6v7h-4v-7a2 2 0 00-2-2 2 2 0 00-2 2v7h-4v-7a6 6 0 016-6zM2 9h4v12H2z" />
                      </svg>
                    </a>
                    <a
                      href="https://facebook.com/ohospital"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 hover:text-white transition"
                      title="Like us on Facebook"
                    >
                      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M18 2h-3a6 6 0 00-6 6v3H7v4h2v8h4v-8h3l1-4h-4V8a2 2 0 012-2h3z" />
                      </svg>
                    </a>
                    <a
                      href="https://github.com/ohospital"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 hover:text-white transition"
                      title="Follow us on GitHub"
                    >
                      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M12 2C6.477 2 2 6.477 2 12c0 4.42 2.865 8.17 6.839 9.49.5.092.682-.217.682-.482 0-.237-.008-.866-.013-1.7-2.782.603-3.369-1.34-3.369-1.34-.454-1.156-1.11-1.463-1.11-1.463-.908-.62.069-.608.069-.608 1.003.07 1.531 1.03 1.531 1.03.89 1.529 2.341 1.544 2.914 1.186.092-.923.35-1.544.636-1.9-2.22-.253-4.555-1.11-4.555-4.943 0-1.091.39-1.984 1.029-2.683-.103-.253-.446-1.27.098-2.647 0 0 .84-.269 2.75 1.025A9.578 9.578 0 0112 6.836c.85.004 1.705.114 2.504.336 1.909-1.294 2.747-1.025 2.747-1.025.546 1.377.203 2.394.1 2.647.64.699 1.028 1.592 1.028 2.683 0 3.842-2.339 4.687-4.566 4.935.359.309.678.919.678 1.852 0 1.336-.012 2.415-.012 2.743 0 .267.18.578.688.48C19.137 20.167 22 16.418 22 12c0-5.523-4.477-10-10-10z" />
                      </svg>
                    </a>
                  </div>

                  <div className="flex gap-6 text-sm text-gray-400">
                    <a href="#privacy" className="hover:text-white transition">
                      Privacy Policy
                    </a>
                    <a href="#terms" className="hover:text-white transition">
                      Terms of Service
                    </a>
                    <a href="#cookies" className="hover:text-white transition">
                      Cookies
                    </a>
                  </div>
                </div>

                <div className="border-t border-gray-800 mt-8 pt-8">
                  <p className="text-center text-sm text-gray-500">
                    &copy; {new Date().getFullYear()} OHospital. All rights reserved.
                  </p>
                </div>
              </div>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
