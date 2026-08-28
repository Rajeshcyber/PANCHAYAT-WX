import { CloudIcon } from './Icons';
import { LOCATION_TREE, DEFAULT_SELECTION } from '../data/locations';
import type { LocationSelection } from '../types';

interface LocationSelectorProps {
  selection: LocationSelection;
  onChange: (next: LocationSelection) => void;
  onGetWeather: () => void;
  isLoading: boolean;
}

function Options({ values }: { values: string[] }) {
  return (
    <>
      {values.map((v) => (
        <option key={v} value={v}>
          {v}
        </option>
      ))}
    </>
  );
}

export default function LocationSelector({ selection, onChange, onGetWeather, isLoading }: LocationSelectorProps) {
  const states = Object.keys(LOCATION_TREE);
  const districts = Object.keys(LOCATION_TREE[selection.state] ?? LOCATION_TREE[DEFAULT_SELECTION.state]);
  const districtTree =
    LOCATION_TREE[selection.state]?.[selection.district] ??
    LOCATION_TREE[DEFAULT_SELECTION.state][DEFAULT_SELECTION.district];
  const mandals = Object.keys(districtTree);

  // Collect all panchayats in the current district for convenient selection
  const allDistrictPanchayats = Object.values(districtTree).flatMap((m) => Object.keys(m.panchayats));
  const panchayats =
    allDistrictPanchayats.length > 0
      ? allDistrictPanchayats
      : Object.keys(districtTree[selection.mandal]?.panchayats ?? {});

  const handleStateChange = (nextState: string) => {
    const dList = Object.keys(LOCATION_TREE[nextState] ?? {});
    const nextDistrict = dList.includes(selection.district) ? selection.district : dList[0] || '';
    const mList = Object.keys(LOCATION_TREE[nextState]?.[nextDistrict] ?? {});
    const nextMandal = mList.includes(selection.mandal) ? selection.mandal : mList[0] || '';
    const pList = Object.keys(LOCATION_TREE[nextState]?.[nextDistrict]?.[nextMandal]?.panchayats ?? {});
    const nextPanchayat = pList.includes(selection.panchayat) ? selection.panchayat : pList[0] || nextMandal;

    onChange({
      state: nextState,
      district: nextDistrict,
      mandal: nextMandal,
      panchayat: nextPanchayat,
    });
  };

  const handleDistrictChange = (nextDistrict: string) => {
    const mList = Object.keys(LOCATION_TREE[selection.state]?.[nextDistrict] ?? {});
    const nextMandal = mList.includes(selection.mandal) ? selection.mandal : mList[0] || '';
    const pList = Object.keys(LOCATION_TREE[selection.state]?.[nextDistrict]?.[nextMandal]?.panchayats ?? {});
    const nextPanchayat = pList.includes(selection.panchayat) ? selection.panchayat : pList[0] || nextMandal;

    onChange({
      ...selection,
      district: nextDistrict,
      mandal: nextMandal,
      panchayat: nextPanchayat,
    });
  };

  const handleMandalChange = (nextMandal: string) => {
    const pList = Object.keys(districtTree[nextMandal]?.panchayats ?? {});
    const nextPanchayat = pList.includes(selection.panchayat) ? selection.panchayat : pList[0] || nextMandal;

    onChange({
      ...selection,
      mandal: nextMandal,
      panchayat: nextPanchayat,
    });
  };

  const handlePanchayatChange = (nextPanchayat: string) => {
    let foundMandal = selection.mandal;
    for (const [mName, mEntry] of Object.entries(districtTree)) {
      if (nextPanchayat in mEntry.panchayats) {
        foundMandal = mName;
        break;
      }
    }

    onChange({
      ...selection,
      mandal: foundMandal,
      panchayat: nextPanchayat,
    });
  };

  return (
    <div className="selector-bar">
      <div className="select-field">
        <label htmlFor="select-state">State</label>
        <select id="select-state" value={selection.state} onChange={(e) => handleStateChange(e.target.value)}>
          <Options values={states} />
        </select>
      </div>
      <div className="select-field">
        <label htmlFor="select-district">District</label>
        <select
          id="select-district"
          value={selection.district}
          onChange={(e) => handleDistrictChange(e.target.value)}
        >
          <Options values={districts} />
        </select>
      </div>
      <div className="select-field">
        <label htmlFor="select-mandal">Mandal</label>
        <select id="select-mandal" value={selection.mandal} onChange={(e) => handleMandalChange(e.target.value)}>
          <Options values={mandals} />
        </select>
      </div>
      <div className="select-field">
        <label htmlFor="select-panchayat">Panchayat</label>
        <select
          id="select-panchayat"
          value={selection.panchayat}
          onChange={(e) => handlePanchayatChange(e.target.value)}
        >
          <Options values={panchayats} />
        </select>
      </div>
      <button className="btn-primary" type="button" disabled={isLoading} onClick={onGetWeather}>
        <span>{isLoading ? <span className="spinner" /> : <CloudIcon />}</span>
        <span>{isLoading ? 'Fetching…' : 'Get Weather'}</span>
      </button>
    </div>
  );
}
