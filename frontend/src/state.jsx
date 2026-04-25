import { createContext, useContext, useState } from "react";

const Ctx = createContext(null);

// Required GapFilling fields are deliberately undefined so the user must enter them
// (0 is a valid answer, but they need to confirm it explicitly).
const EMPTY_PROFILE = {
  state: "NY",
  job_loss_date: null,
  separation_type: null,
  household_size: undefined,
  monthly_rent: undefined,
  monthly_utilities: undefined,
  other_household_income: undefined,
  has_chronic_condition: false,
  has_pregnancy: false,
  already_filed_ui: false,
  already_received_denial: false,
  quarterly_wages: {},
};

export function ProfileProvider({ children }) {
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [results, setResults] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [screen, setScreen] = useState("landing");

  const update = (patch) => setProfile((p) => ({ ...p, ...patch }));

  return (
    <Ctx.Provider value={{ profile, update, results, setResults, conflicts, setConflicts, screen, setScreen }}>
      {children}
    </Ctx.Provider>
  );
}

export function useProfile() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useProfile outside ProfileProvider");
  return v;
}
