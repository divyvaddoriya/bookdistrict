import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { Users, Building2, DollarSign, BarChart3, CheckCircle2, XCircle, Clock } from "lucide-react";

interface Stats { total_end_users: number; total_active_owners: number; total_platform_bookings: number; total_platform_revenue_cents: number; top_performing_shows: Array<{ title: string; tickets_sold: number }>; }
interface PendingUser { id: string; identifier: string; full_name: string; role: string; approval_status: string; created_at: string; }

export function AdminDashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [pendingUsers, setPendingUsers] = useState<PendingUser[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"overview" | "approvals">("overview");
  const [msg, setMsg] = useState("");

  const fetchAll = async () => {
    await Promise.allSettled([
      api.get("/stats/admin").then(({ data }) => setStats(data)),
      api.get("/admin/pending-users").then(({ data }) => setPendingUsers(data.users)),
    ]);
    setIsLoading(false);
  };

  useEffect(() => { fetchAll(); }, []);

  const handleApproval = async (userId: string, action: "approve" | "reject") => {
    setMsg("");
    try {
      await api.post(`/admin/${action}-user`, { user_id: userId });
      setMsg(`User ${action}d successfully!`);
      fetchAll();
    } catch (e: any) {
      setMsg(e.response?.data?.detail || "Error");
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-3xl font-black text-gray-900">Admin Dashboard</h1>
        <p className="text-gray-500 mt-1">Platform-wide overview and management</p>
      </div>

      <div className="flex gap-1 bg-gray-100 p-1 rounded-xl mb-8 w-fit">
        {[["overview", "Platform Stats"], ["approvals", `Approvals (${pendingUsers.length})`]].map(([key, label]) => (
          <button key={key} onClick={() => setActiveTab(key as any)}
            className={`px-5 py-2 rounded-lg text-sm font-bold transition-all ${activeTab === key ? "bg-white text-primary shadow-sm" : "text-gray-500 hover:text-gray-700"}`}>
            {label}
          </button>
        ))}
      </div>

      {msg && <div className="p-3 mb-4 bg-green-50 text-green-700 text-sm rounded-xl border border-green-200">{msg}</div>}

      {activeTab === "overview" && (
        <div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {[
              { label: "End Users", value: stats?.total_end_users ?? "—", icon: Users, color: "text-blue-600", bg: "bg-blue-50" },
              { label: "Active Owners", value: stats?.total_active_owners ?? "—", icon: Building2, color: "text-purple-600", bg: "bg-purple-50" },
              { label: "Platform Bookings", value: stats?.total_platform_bookings ?? "—", icon: BarChart3, color: "text-primary", bg: "bg-teal-50" },
              { label: "Revenue", value: stats ? `₹${(stats.total_platform_revenue_cents / 100).toFixed(0)}` : "—", icon: DollarSign, color: "text-green-600", bg: "bg-green-50" },
            ].map(({ label, value, icon: Icon, color, bg }) => (
              <div key={label} className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 flex items-center gap-4">
                <div className={`w-12 h-12 rounded-xl ${bg} flex items-center justify-center ${color}`}>
                  <Icon className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-2xl font-black text-gray-900">{isLoading ? "—" : value}</p>
                  <p className="text-sm text-gray-500">{label}</p>
                </div>
              </div>
            ))}
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6">
            <h3 className="font-black text-gray-900 mb-4">Top Performing Shows</h3>
            {isLoading ? <div className="h-32 bg-gray-50 rounded-xl animate-pulse" /> :
              stats?.top_performing_shows?.length ? (
                <div className="space-y-3">
                  {stats.top_performing_shows.map((s, i) => (
                    <div key={i} className="flex items-center gap-3">
                      <span className="w-6 h-6 rounded-full bg-primary/10 text-primary text-xs font-black flex items-center justify-center">{i + 1}</span>
                      <span className="flex-1 font-semibold text-sm text-gray-800">{s.title}</span>
                      <div className="flex items-center gap-3">
                        <div className="h-2 rounded-full bg-primary" style={{ width: `${Math.max(40, (s.tickets_sold / (stats.top_performing_shows[0].tickets_sold || 1)) * 120)}px` }} />
                        <span className="text-sm font-black text-primary w-20 text-right">{s.tickets_sold} sold</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : <p className="text-gray-400 text-sm">No show data yet.</p>
            }
          </div>
        </div>
      )}

      {activeTab === "approvals" && (
        <div>
          {pendingUsers.length === 0 ? (
            <div className="bg-gray-50 rounded-2xl p-10 text-center border border-gray-100">
              <CheckCircle2 className="w-8 h-8 mx-auto mb-3 text-green-400" />
              <p className="font-semibold text-gray-500">All caught up! No pending approvals.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {pendingUsers.map(u => (
                <div key={u.id} className="bg-white rounded-2xl border border-gray-100 shadow-sm p-5 flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-full bg-gray-100 flex items-center justify-center font-black text-gray-500">
                      {u.full_name[0]}
                    </div>
                    <div>
                      <p className="font-bold text-gray-900">{u.full_name}</p>
                      <p className="text-sm text-gray-500">{u.identifier}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="bg-orange-100 text-orange-700 text-xs font-bold px-2 py-0.5 rounded-md">{u.role.replace("_", " ")}</span>
                        <span className="text-xs text-gray-400 flex items-center gap-1"><Clock className="w-3 h-3" />
                          {new Date(u.created_at).toLocaleDateString("en-IN")}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => handleApproval(u.id, "approve")}
                      className="flex items-center gap-1.5 px-4 py-2 bg-green-500 text-white text-sm font-bold rounded-xl hover:bg-green-600 transition-all">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button onClick={() => handleApproval(u.id, "reject")}
                      className="flex items-center gap-1.5 px-4 py-2 bg-red-500 text-white text-sm font-bold rounded-xl hover:bg-red-600 transition-all">
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
