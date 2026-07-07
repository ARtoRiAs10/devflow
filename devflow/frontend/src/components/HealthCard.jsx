export default function HealthCard({ name, health, details }) {
  const up = health?.status === 'healthy';
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-gray-700">{name}</span>
        <span className={[
          'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold',
          up ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-600',
        ].join(' ')}>
          <span className={[
            'w-1.5 h-1.5 rounded-full animate-pulse',
            up ? 'bg-green-500' : 'bg-red-500',
          ].join(' ')} />
          {up ? 'Healthy' : 'Unhealthy'}
        </span>
      </div>
      {details && (
        <div className="space-y-1">
          {details.map(([k, v]) => (
            <div key={k} className="flex justify-between text-xs">
              <span className="text-gray-400">{k}</span>
              <span className="text-gray-600 font-mono">{v}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
