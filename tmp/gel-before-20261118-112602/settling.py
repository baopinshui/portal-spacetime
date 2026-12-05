"""Observable-based cessation of deformation, after the first rim encounter."""
from collections import deque

class Settling:
    def __init__(self,settings,initial_energy):
        self.settings=settings;self.energy=max(abs(initial_energy),1e-30)
        self.history=deque();self.encountered=False;self.encounter_time=None

    def observe(self,row):
        p=self.settings
        if row['nodes_in_curved_rim']>0 and not self.encountered:
            self.encountered=True;self.encounter_time=row['t']
        self.history.append(dict(row))
        # Keep the oldest sample bracketing the entire requested hold interval.
        while len(self.history)>1 and self.history[1]['t']<=row['t']-p['hold_seconds']:
            self.history.popleft()
        if not self.encountered or row['t']<p['minimum_seconds']:return False
        if row['t']-self.encounter_time<p['hold_seconds']-1e-10:return False
        if row['t']-self.history[0]['t']<p['hold_seconds']-1e-10:return False
        h=list(self.history)
        if any(x['max_log_length_rate_s']>p['max_log_length_rate_s'] or
               x['rms_log_length_rate_s']>p['rms_log_length_rate_s'] for x in h):return False
        if max(x['volume_average_damage'] for x in h)-min(x['volume_average_damage'] for x in h)>p['damage_change']:return False
        if len({x['failed_elements'] for x in h})!=1:return False
        for field in ['elastic_J','contact_J']:
            if (max(x[field] for x in h)-min(x[field] for x in h))/self.energy>p['energy_change_fraction']:return False
        dissipation=(row['heat_J']+row['fracture_J']-h[0]['heat_J']-h[0]['fracture_J'])/self.energy
        return dissipation<=p['energy_change_fraction']
