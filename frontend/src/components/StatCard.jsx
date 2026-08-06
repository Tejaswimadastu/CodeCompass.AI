import React from 'react';

const StatCard = ({ title, value, icon: Icon, description, gradient = "from-indigo-500 to-purple-600" }) => {
  return (
    <div className="glass-card p-5 rounded-2xl relative overflow-hidden group">
      {/* Background ambient glow */}
      <div className={`absolute -right-6 -bottom-6 w-24 h-24 rounded-full bg-gradient-to-br ${gradient} opacity-10 group-hover:opacity-25 transition-opacity duration-300 blur-xl`}></div>
      
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</p>
          <h3 className="text-3xl font-extrabold text-white mt-1.5 tracking-tight font-mono">{value}</h3>
          {description && (
            <p className="text-xs text-slate-500 mt-1">{description}</p>
          )}
        </div>
        
        <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${gradient} p-0.5 shadow-lg shadow-indigo-500/10`}>
          <div className="w-full h-full bg-[#151C28] rounded-[10px] flex items-center justify-center">
            <Icon className="w-6 h-6 text-indigo-300" />
          </div>
        </div>
      </div>
    </div>
  );
};

export default StatCard;
