const controlClass =
  "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"

export function Button({ className = "", type = "button", ...props }) {
  return (
    <button
      type={type}
      className={`rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
      {...props}
    />
  )
}

export function Input({ className = "", ...props }) {
  return <input className={`${controlClass} ${className}`} {...props} />
}

export function Select({ className = "", ...props }) {
  return <select className={`${controlClass} ${className}`} {...props} />
}

export function Option(props) {
  return <option {...props} />
}

export function Card({ className = "", ...props }) {
  return (
    <section
      className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}
      {...props}
    />
  )
}

export function Form({ className = "", ...props }) {
  return <form className={`space-y-4 ${className}`} {...props} />
}

export function Table({ className = "", ...props }) {
  return (
    <div className="overflow-x-auto">
      <table className={`w-full border-collapse text-left text-sm ${className}`} {...props} />
    </div>
  )
}

export function TableBody(props) {
  return <tbody {...props} />
}

export function TableRow({ className = "", ...props }) {
  return <tr className={`border-b border-slate-200 last:border-0 ${className}`} {...props} />
}

export function TableCell({ className = "", ...props }) {
  return <td className={`px-3 py-3 align-top ${className}`} {...props} />
}
