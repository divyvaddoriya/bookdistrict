import { useState } from "react";
import { Database, Mail, Lock, Bell, Globe, Save } from "lucide-react";

export function AdminSettings() {
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const [settings, setSettings] = useState({
    // Platform Settings
    platformName: "BookDistrict",
    platformEmail: "admin@bookdistrict.com",
    supportEmail: "support@bookdistrict.com",
    
    // Booking Settings
    seatLockDuration: "5",
    maxSeatsPerBooking: "10",
    bookingCancellationWindow: "24",
    
    // Email Settings
    smtpHost: "smtp.gmail.com",
    smtpPort: "587",
    smtpUsername: "",
    smtpUseTLS: true,
    
    // Security Settings
    otpTTL: "300",
    otpMaxAttempts: "5",
    accessTokenTTL: "3600",
    refreshTokenTTL: "604800",
    
    // Notification Settings
    enableEmailNotifications: true,
    enableBookingConfirmations: true,
    enableApprovalNotifications: true,
  });

  const handleSave = async () => {
    try {
      setIsSaving(true);
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 1000));
      showNotification("success", "Settings saved successfully!");
    } catch (error) {
      showNotification("error", "Failed to save settings");
    } finally {
      setIsSaving(false);
    }
  };

  const showNotification = (type: "success" | "error", message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 3000);
  };

  return (
    <div className="p-8">
      {/* Notification */}
      {notification && (
        <div
          className={`mb-6 p-4 rounded-2xl border ${
            notification.type === "success"
              ? "bg-green-50 text-green-700 border-green-200"
              : "bg-red-50 text-red-700 border-red-200"
          }`}
        >
          <p className="font-semibold">{notification.message}</p>
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-black text-gray-900 mb-2">Platform Settings</h1>
          <p className="text-gray-500 font-medium">Configure platform-wide settings and preferences</p>
        </div>
        <button
          onClick={handleSave}
          disabled={isSaving}
          className="px-6 py-3 bg-[#FF6B6B] text-white font-bold rounded-xl hover:bg-[#FF8787] transition-all shadow-md shadow-[#FF6B6B]/20 flex items-center gap-2 disabled:opacity-50"
        >
          <Save className="w-5 h-5" />
          {isSaving ? "Saving..." : "Save Changes"}
        </button>
      </div>

      <div className="space-y-6">
        {/* Platform Settings */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-blue-50 flex items-center justify-center">
              <Globe className="w-6 h-6 text-blue-500" />
            </div>
            <div>
              <h2 className="text-xl font-black text-gray-900">Platform Settings</h2>
              <p className="text-sm text-gray-500">Basic platform configuration</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Platform Name</label>
              <input
                type="text"
                value={settings.platformName}
                onChange={(e) => setSettings({ ...settings, platformName: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Platform Email</label>
              <input
                type="email"
                value={settings.platformEmail}
                onChange={(e) => setSettings({ ...settings, platformEmail: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Support Email</label>
              <input
                type="email"
                value={settings.supportEmail}
                onChange={(e) => setSettings({ ...settings, supportEmail: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>
          </div>
        </div>

        {/* Booking Settings */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-purple-50 flex items-center justify-center">
              <Database className="w-6 h-6 text-purple-500" />
            </div>
            <div>
              <h2 className="text-xl font-black text-gray-900">Booking Settings</h2>
              <p className="text-sm text-gray-500">Configure booking behavior</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Seat Lock Duration (minutes)</label>
              <input
                type="number"
                value={settings.seatLockDuration}
                onChange={(e) => setSettings({ ...settings, seatLockDuration: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Max Seats Per Booking</label>
              <input
                type="number"
                value={settings.maxSeatsPerBooking}
                onChange={(e) => setSettings({ ...settings, maxSeatsPerBooking: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Cancellation Window (hours)</label>
              <input
                type="number"
                value={settings.bookingCancellationWindow}
                onChange={(e) => setSettings({ ...settings, bookingCancellationWindow: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>
          </div>
        </div>

        {/* Email Settings */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-green-50 flex items-center justify-center">
              <Mail className="w-6 h-6 text-green-500" />
            </div>
            <div>
              <h2 className="text-xl font-black text-gray-900">Email Settings</h2>
              <p className="text-sm text-gray-500">Configure SMTP and email delivery</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">SMTP Host</label>
              <input
                type="text"
                value={settings.smtpHost}
                onChange={(e) => setSettings({ ...settings, smtpHost: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">SMTP Port</label>
              <input
                type="number"
                value={settings.smtpPort}
                onChange={(e) => setSettings({ ...settings, smtpPort: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">SMTP Username</label>
              <input
                type="text"
                value={settings.smtpUsername}
                onChange={(e) => setSettings({ ...settings, smtpUsername: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                placeholder="your-email@gmail.com"
              />
            </div>

            <div className="flex items-center gap-3 pt-8">
              <input
                type="checkbox"
                id="smtpUseTLS"
                checked={settings.smtpUseTLS}
                onChange={(e) => setSettings({ ...settings, smtpUseTLS: e.target.checked })}
                className="w-5 h-5 rounded border-gray-300 text-[#FF6B6B] focus:ring-[#FF6B6B]"
              />
              <label htmlFor="smtpUseTLS" className="text-sm font-bold text-gray-700">
                Use TLS
              </label>
            </div>
          </div>
        </div>

        {/* Security Settings */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-red-50 flex items-center justify-center">
              <Lock className="w-6 h-6 text-red-500" />
            </div>
            <div>
              <h2 className="text-xl font-black text-gray-900">Security Settings</h2>
              <p className="text-sm text-gray-500">Configure authentication and security</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">OTP TTL (seconds)</label>
              <input
                type="number"
                value={settings.otpTTL}
                onChange={(e) => setSettings({ ...settings, otpTTL: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">OTP Max Attempts</label>
              <input
                type="number"
                value={settings.otpMaxAttempts}
                onChange={(e) => setSettings({ ...settings, otpMaxAttempts: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Access Token TTL (seconds)</label>
              <input
                type="number"
                value={settings.accessTokenTTL}
                onChange={(e) => setSettings({ ...settings, accessTokenTTL: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>

            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 block">Refresh Token TTL (seconds)</label>
              <input
                type="number"
                value={settings.refreshTokenTTL}
                onChange={(e) => setSettings({ ...settings, refreshTokenTTL: e.target.value })}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>
          </div>
        </div>

        {/* Notification Settings */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-yellow-50 flex items-center justify-center">
              <Bell className="w-6 h-6 text-yellow-500" />
            </div>
            <div>
              <h2 className="text-xl font-black text-gray-900">Notification Settings</h2>
              <p className="text-sm text-gray-500">Configure notification preferences</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-gray-50 rounded-2xl">
              <div>
                <p className="text-sm font-bold text-gray-900">Email Notifications</p>
                <p className="text-xs text-gray-500">Send email notifications to users</p>
              </div>
              <input
                type="checkbox"
                checked={settings.enableEmailNotifications}
                onChange={(e) => setSettings({ ...settings, enableEmailNotifications: e.target.checked })}
                className="w-5 h-5 rounded border-gray-300 text-[#FF6B6B] focus:ring-[#FF6B6B]"
              />
            </div>

            <div className="flex items-center justify-between p-4 bg-gray-50 rounded-2xl">
              <div>
                <p className="text-sm font-bold text-gray-900">Booking Confirmations</p>
                <p className="text-xs text-gray-500">Send confirmation emails for bookings</p>
              </div>
              <input
                type="checkbox"
                checked={settings.enableBookingConfirmations}
                onChange={(e) => setSettings({ ...settings, enableBookingConfirmations: e.target.checked })}
                className="w-5 h-5 rounded border-gray-300 text-[#FF6B6B] focus:ring-[#FF6B6B]"
              />
            </div>

            <div className="flex items-center justify-between p-4 bg-gray-50 rounded-2xl">
              <div>
                <p className="text-sm font-bold text-gray-900">Approval Notifications</p>
                <p className="text-xs text-gray-500">Notify users when their account is approved</p>
              </div>
              <input
                type="checkbox"
                checked={settings.enableApprovalNotifications}
                onChange={(e) => setSettings({ ...settings, enableApprovalNotifications: e.target.checked })}
                className="w-5 h-5 rounded border-gray-300 text-[#FF6B6B] focus:ring-[#FF6B6B]"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
