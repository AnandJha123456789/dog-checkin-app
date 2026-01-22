import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.PROD ? '/api' : 'http://localhost:5001/api';

const formatET = (dateString) => {
  if (!dateString) return 'Never';
  return new Date(dateString).toLocaleString('en-US', {
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    second: '2-digit',
  });
};

// --- Reusable Button Component ---
function ActionButton({ onClick, children, color = '#007bff' }) {
  return (
    <button onClick={onClick} style={{ backgroundColor: color, color: 'white', border: 'none', padding: '10px 15px', borderRadius: '5px', cursor: 'pointer', marginRight: '10px' }}>
      {children}
    </button>
  );
}

// --- Status Display Component ---
function StatusDisplay({ status, error }) {
  if (error) return <p style={{ color: 'red' }}>{error}</p>;
  if (!status) return <p>Loading status...</p>;

  const isPingFail = status.last_scan_result && status.last_scan_result.toLowerCase().includes('ping failed');

  // --- NEW TIMER LOGIC ---
  let alert1Deadline = null;
  let alert2Deadline = null;
  if (status.last_seen) {
    const lastSeenDate = new Date(status.last_seen);
    alert1Deadline = new Date(lastSeenDate.getTime() + 24 * 60 * 60 * 1000);
    alert2Deadline = new Date(lastSeenDate.getTime() + 36 * 60 * 60 * 1000);
  }

  return (
    <div>
      <p><strong>Last Seen (ET):</strong> {formatET(status.last_seen)}</p>
      <p><strong>Service Status:</strong> 
        {status.is_enabled ? <span style={{color: 'green'}}>Enabled</span> : <span style={{color: 'red'}}>Disabled</span>}
      </p>
      {!status.is_enabled && status.disabled_until && (
        <p><strong>Scheduled to Re-enable (ET):</strong> {formatET(status.disabled_until)}</p>
      )}
      
      {/* --- NEW TIMER DISPLAY --- */}
      {status.is_enabled && alert1Deadline && (
        <div style={{ marginTop: '15px' }}>
          <p><strong>24-Hour Alert Deadline (ET):</strong> {formatET(alert1Deadline)}</p>
          <p><strong>36-Hour Alert Deadline (ET):</strong> {formatET(alert2Deadline)}</p>
        </div>
      )}
      
      <p><strong>Alert 1 Sent:</strong> {status.alert_1_sent_at ? <span style={{color: 'orange'}}>{formatET(status.alert_1_sent_at)}</span> : 'No'}</p>
      <p><strong>Alert 2 Sent:</strong> {status.alert_2_sent_at ? <span style={{color: 'red'}}>{formatET(status.alert_2_sent_at)}</span> : 'No'}</p>

      <p><strong>Phone MAC Address:</strong> {status.phone_mac_address}</p>

      {status.last_scan_result && (
        <div style={{ marginTop: '15px' }}>
          <h4 style={{ marginBottom: '5px' }}>Last Scan Diagnostic:</h4>
          {isPingFail ? (
            <p style={{ color: 'orange', fontWeight: 'bold' }}>{status.last_scan_result}</p>
          ) : (
            <pre style={{ backgroundColor: '#e9ecef', border: '1px solid #ced4da', padding: '10px', borderRadius: '5px', whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
              <code>{status.last_scan_result}</code>
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

// --- NEW COMPONENT FOR PINGING ---
function PingControl() {
  const [ipAddress, setIpAddress] = useState('');

  const handlePing = async (e) => {
    e.preventDefault();
    if (!ipAddress) {
      alert('Please enter an IP address to ping.');
      return;
    }
    try {
      const response = await axios.post(`${API_URL}/ping`, { ip_address: ipAddress });
      alert(response.data.message);
    } catch (err) {
      alert('Failed to send ping command.');
      console.error(err);
    }
  };
  
  return (
    <div style={{ marginBottom: '20px' }}>
      <h3>Warm Up ARP Cache (Ping Phone)</h3>
      <form onSubmit={handlePing}>
        <input
          type="text"
          value={ipAddress}
          onChange={(e) => setIpAddress(e.target.value)}
          placeholder="e.g., 10.0.0.157"
          style={{ padding: '8px', marginRight: '10px', width: '200px' }}
        />
        <ActionButton type="submit">Ping IP</ActionButton>
      </form>
    </div>
  )
}

// --- Controls Component ---
function Controls({ status, refreshStatus }) {
  const [macAddress, setMacAddress] = useState(status?.phone_mac_address || '');
  const [disableUntil, setDisableUntil] = useState('');

  useEffect(() => {
    if (status) setMacAddress(status.phone_mac_address);
  }, [status]);

  const handleManualScan = async () => {
    try {
      await axios.post(`${API_URL}/scan/trigger`);
      alert('Scan triggered! Wait a few moments for update.');
      setTimeout(refreshStatus, 5000);
    } catch (err) {
      alert('Failed to trigger scan.');
    }
  };

  const handleEnableService = async () => {
    try {
      await axios.post(`${API_URL}/settings/update`, { is_enabled: true });
      refreshStatus();
    } catch (err) {
      alert('Failed to enable service.');
    }
  };

  const handleDisableUntil = async (e) => {
    e.preventDefault();
    if (!disableUntil) return alert("Select a date/time.");
    try {
      await axios.post(`${API_URL}/settings/update`, { disabled_until: disableUntil });
      refreshStatus();
    } catch (err) {
      alert('Failed to schedule disable.');
    }
  };

  const handleUpdateMac = async (e) => {
    e.preventDefault();
    if (!macAddress || macAddress.length !== 17) return alert("Invalid MAC format.");
    try {
      await axios.post(`${API_URL}/settings/update`, { phone_mac_address: macAddress });
      refreshStatus();
      alert('MAC updated.');
    } catch (err) {
      alert('Failed to update MAC.');
    }
  };

  return (
    <div>
      <div style={{ marginBottom: '20px' }}>
        <h3>Service Control</h3>
        {status?.is_enabled ? (
           <form onSubmit={handleDisableUntil}>
             <input type="datetime-local" value={disableUntil} onChange={(e) => setDisableUntil(e.target.value)} style={{ padding: '8px', marginRight: '10px' }} />
             <ActionButton type="submit" color="#dc3545">Disable Until</ActionButton>
           </form>
        ) : (
           <ActionButton onClick={handleEnableService} color="#28a745">Enable Now</ActionButton>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <h3>Manual Actions</h3>
        <ActionButton onClick={handleManualScan} color="#17a2b8">Trigger Scan</ActionButton>
      </div>

      <PingControl />

      <div style={{ marginTop: '20px', borderTop: '1px solid #eee', paddingTop: '10px' }}>
        <h4>Configuration</h4>
        <form onSubmit={handleUpdateMac}>
          <input type="text" value={macAddress} onChange={(e) => setMacAddress(e.target.value)} placeholder="00:1A:2B:3C:4D:5E" style={{ padding: '8px', marginRight: '10px', width: '200px' }} />
          <ActionButton type="submit" color="#6c757d">Update MAC</ActionButton>
        </form>
      </div>
    </div>
  );
}

// --- Main App Component ---
function App() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState('');

  const fetchStatus = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/status`);
      setStatus(response.data);
      setError('');
    } catch (err) {
      console.error("Error fetching status:", err);
      setError('Could not connect to the backend. Is it running?');
    }
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  return (
    <div style={{ maxWidth: '600px', margin: 'auto' }}>
      <h1>Dog Check-in Dashboard</h1>
      <div style={{ border: '1px solid #ccc', padding: '20px', borderRadius: '8px', backgroundColor: '#fff', marginBottom: '20px' }}>
        <h2>System Status</h2>
        <StatusDisplay status={status} error={error} />
      </div>
      <div style={{ border: '1px solid #ccc', padding: '20px', borderRadius: '8px', backgroundColor: '#fff' }}>
        <h2>Controls</h2>
        <Controls status={status} refreshStatus={fetchStatus} />
      </div>
    </div>
  );
}

export default App;