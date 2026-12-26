export default function SettingsPage() {
  return <>
    <div className="page-heading"><div><h2>Settings</h2><p>Manage your account preferences.</p></div></div>
    <section className="card content-card"><h3 className="section-title">Account settings</h3><div className="settings-row"><div><strong>Profile information</strong><p>Customer profile editing will be available after secure account integration.</p></div><span className="settings-state">Coming soon</span></div><div className="settings-row"><div><strong>Security</strong><p>Password, multi-factor authentication and active sessions.</p></div><span className="settings-state">Coming soon</span></div><div className="settings-row"><div><strong>Notifications</strong><p>Manage account and transfer notifications.</p></div><span className="settings-state">Coming soon</span></div><p className="demo-notice">This page is a user-interface preview. Account settings are not yet connected to the backend.</p></section>
  </>;
}
