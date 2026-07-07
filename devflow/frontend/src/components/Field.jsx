export default function Field({ label, required, children }) {
  return (
    <div>
      <label className="block text-xs font-medium text-gray-600 mb-1.5">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      {children}
    </div>
  );
}

export function Input({ className = '', ...props }) {
  return (
    <input
      className={[
        'w-full px-3 py-2 text-sm border border-gray-300 rounded-lg',
        'focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent',
        'placeholder:text-gray-400',
        className,
      ].join(' ')}
      {...props}
    />
  );
}
