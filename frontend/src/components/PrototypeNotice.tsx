import { InfoIcon } from './Icons';

export default function PrototypeNotice() {
  return (
    <div className="prototype-notice">
      <div className="icon-wrap">
        <InfoIcon />
      </div>
      <div>
        <h4>DEMO LOCATIONS</h4>
        <p>
          <strong>Prototype coordinates</strong> for Krishna District demo locations. Weather values are calculated
          from <strong>synthetic weather data</strong> using Inverse Distance Weighting (IDW). Coordinates are not
          official LGD Panchayat boundaries, and data does not reflect live IMD observations.
        </p>
      </div>
    </div>
  );
}
