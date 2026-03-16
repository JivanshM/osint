import './ScoreGauge.css';

export default function ScoreGauge({ score, label, size = 100 }) {
  const radius = (size - 10) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  const getColor = (s) => {
    if (s >= 70) return 'var(--accent-green)';
    if (s >= 40) return 'var(--accent-yellow)';
    return 'var(--accent-red)';
  };

  return (
    <div className="score-gauge">
      <div className="score-ring" style={{ width: size, height: size }}>
        <svg width={size} height={size}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--border-subtle)"
            strokeWidth="5"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={getColor(score)}
            strokeWidth="5"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 1s ease' }}
          />
        </svg>
        <span className="score-value" style={{ color: getColor(score) }}>
          {score}
        </span>
      </div>
      {label && <span className="score-label">{label}</span>}
    </div>
  );
}
