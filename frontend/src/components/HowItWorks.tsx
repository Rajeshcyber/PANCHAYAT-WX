import { PinIcon } from './Icons';

const STEPS = ['Weather Observations', 'Distance Calculation', 'Inverse Distance Weighting', 'Panchayat Weather Estimate'];

function ArrowIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function HowItWorks() {
  return (
    <section className="panel how-it-works">
      <div className="panel-header">
        <div className="panel-title">
          <PinIcon />
          <div>
            <h3>How PANCHAYAT-WX Works</h3>
            <p className="subtitle">From block-level observations to a panchayat-level estimate</p>
          </div>
        </div>
      </div>
      <div className="flow-diagram">
        {STEPS.map((step, i) => (
          <div style={{ display: 'contents' }} key={step}>
            <div className="flow-step">
              <span className="flow-step-index">{i + 1}</span>
              <span className="flow-step-label">{step}</span>
            </div>
            {i < STEPS.length - 1 && (
              <span className="flow-arrow">
                <ArrowIcon />
              </span>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
