import { useState, useEffect } from "react";
import { User, Mail, Calendar, Shield, Save, X } from "lucide-react";
import { api } from "../../lib/api";

interface UserProfile {
  id: string;
  identifier: string;
  full_name: string;
  role: string;
  approval_status: string;
  created_at: string;
}

export function UserProfile() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);

  const [formData, setFormData] = useState({
    full_name: "",
    identifier: "",
  });

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      setIsLoading(true);
      const response = await api.get("/auth/me");
      setProfile(response.data);
      setFormData({
        full_name: response.data.full_name,
        identifier: response.data.identifier,
      });
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to load profile");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setIsSaving(true);
      await api.put("/auth/profile", formData);
      await fetchProfile();
      setIsEditing(false);
      showNotification("success", "Profile updated successfully!");
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to update profile");
    } finally {
      setIsSaving(false);
    }
  };

  const showNotification = (type: "success" | "error", message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 3000);
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  };

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case "ADMIN":
        return "bg-purple-100 text-purple-700";
      case "MULTIPLEX_OWNER":
        return "bg-blue-100 text-blue-700";
      case "HOST":
        return "bg-green-100 text-green-700";
      default:
        return "bg-gray-100 text-gray-700";
    }
  };

  const getApprovalBadgeColor = (status: string) => {
    switch (status) {
      case "APPROVED":
        return "bg-green-100 text-green-700";
      case "PENDING":
        return "bg-yellow-100 text-yellow-700";
      case "REJECTED":
        return "bg-red-100 text-red-700";
      default:
        return "bg-gray-100 text-gray-700";
    }
  };

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="max-w-4xl mx-auto space-y-6">
          <div className="h-12 bg-gray-100 rounded-2xl animate-pulse" />
          <div className="h-96 bg-gray-100 rounded-3xl animate-pulse" />
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="p-8">
        <div className="max-w-4xl mx-auto">
          <div className="bg-red-50 text-red-700 rounded-3xl p-8 text-center border border-red-200">
            <p className="font-bold text-lg">Failed to load profile</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="max-w-4xl mx-auto">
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
            <h1 className="text-4xl font-black text-gray-900 mb-2">My Profile</h1>
            <p className="text-gray-500 font-medium">Manage your account information</p>
          </div>
          {!isEditing ? (
            <button
              onClick={() => setIsEditing(true)}
              className="px-6 py-3 bg-[#FF6B6B] text-white font-bold rounded-xl hover:bg-[#FF8787] transition-all shadow-md shadow-[#FF6B6B]/20"
            >
              Edit Profile
            </button>
          ) : (
            <div className="flex gap-3">
              <button
                onClick={() => {
                  setIsEditing(false);
                  setFormData({
                    full_name: profile.full_name,
                    identifier: profile.identifier,
                  });
                }}
                className="px-6 py-3 bg-gray-100 text-gray-700 font-bold rounded-xl hover:bg-gray-200 transition-all"
              >
                <X className="w-5 h-5 inline mr-2" />
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="px-6 py-3 bg-[#FF6B6B] text-white font-bold rounded-xl hover:bg-[#FF8787] transition-all shadow-md shadow-[#FF6B6B]/20 disabled:opacity-50"
              >
                <Save className="w-5 h-5 inline mr-2" />
                {isSaving ? "Saving..." : "Save Changes"}
              </button>
            </div>
          )}
        </div>

        {/* Profile Card */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          {/* Avatar Section */}
          <div className="flex items-center gap-6 mb-8 pb-8 border-b border-gray-100">
            <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-[#FF6B6B] to-[#FF8787] flex items-center justify-center">
              <User className="w-12 h-12 text-white" />
            </div>
            <div>
              <h2 className="text-2xl font-black text-gray-900 mb-1">{profile.full_name}</h2>
              <p className="text-gray-500 font-medium">{profile.identifier}</p>
              <div className="flex gap-2 mt-3">
                <span className={`px-3 py-1 rounded-lg text-xs font-bold ${getRoleBadgeColor(profile.role)}`}>
                  {profile.role}
                </span>
                <span className={`px-3 py-1 rounded-lg text-xs font-bold ${getApprovalBadgeColor(profile.approval_status)}`}>
                  {profile.approval_status}
                </span>
              </div>
            </div>
          </div>

          {/* Profile Fields */}
          <div className="space-y-6">
            {/* Full Name */}
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 flex items-center gap-2">
                <User className="w-4 h-4" />
                Full Name
              </label>
              {isEditing ? (
                <input
                  type="text"
                  value={formData.full_name}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                  placeholder="Enter your full name"
                />
              ) : (
                <p className="text-gray-900 font-semibold text-lg">{profile.full_name}</p>
              )}
            </div>

            {/* Email */}
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 flex items-center gap-2">
                <Mail className="w-4 h-4" />
                Email
              </label>
              {isEditing ? (
                <input
                  type="email"
                  value={formData.identifier}
                  onChange={(e) => setFormData({ ...formData, identifier: e.target.value })}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                  placeholder="Enter your email"
                />
              ) : (
                <p className="text-gray-900 font-semibold text-lg">{profile.identifier}</p>
              )}
            </div>

            {/* Role (Read-only) */}
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 flex items-center gap-2">
                <Shield className="w-4 h-4" />
                Role
              </label>
              <p className="text-gray-900 font-semibold text-lg">{profile.role}</p>
              <p className="text-xs text-gray-500 mt-1">Role cannot be changed</p>
            </div>

            {/* Member Since */}
            <div>
              <label className="text-sm font-bold text-gray-700 mb-2 flex items-center gap-2">
                <Calendar className="w-4 h-4" />
                Member Since
              </label>
              <p className="text-gray-900 font-semibold text-lg">{formatDate(profile.created_at)}</p>
            </div>
          </div>
        </div>

        {/* Security Section */}
        <div className="mt-6 bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
          <h3 className="text-xl font-black text-gray-900 mb-4">Security</h3>
          <div className="space-y-4">
            <button className="w-full px-6 py-4 bg-gray-50 text-gray-700 font-bold rounded-xl hover:bg-gray-100 transition-all text-left flex items-center justify-between">
              <span>Change Password</span>
              <span className="text-gray-400">→</span>
            </button>
            <button className="w-full px-6 py-4 bg-gray-50 text-gray-700 font-bold rounded-xl hover:bg-gray-100 transition-all text-left flex items-center justify-between">
              <span>Two-Factor Authentication</span>
              <span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded-lg">Coming Soon</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
