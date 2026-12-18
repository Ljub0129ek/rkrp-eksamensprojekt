-- Syntetiske pendlerrejser til test og demo.
-- Alle id'er er opfundet. Ingen rigtige personer, ingen lokationer.

INSERT INTO journey_watch (journey_id, status, registered_at) VALUES
  ('syn-pendler-01', 'active', '2026-12-18 06:00:00'),
  ('syn-pendler-02', 'active', '2026-12-18 06:00:00'),
  ('syn-pendler-03', 'active', '2026-12-18 06:00:00'),
  ('syn-pendler-04', 'active', '2026-12-18 06:00:00'),
  ('syn-pendler-05', 'active', '2026-12-18 06:00:00'),
  ('syn-pendler-06', 'active', '2026-12-18 06:00:00');

INSERT INTO transfer (transfer_id, journey_id, from_line_id, to_line_id, buffer_minutes, sequence_no) VALUES
  ('syn-pendler-01-t1', 'syn-pendler-01', 'TOG-A', 'BUS-5A', 6, 1),
  ('syn-pendler-02-t1', 'syn-pendler-02', 'TOG-A', 'METRO-M1', 4, 1),
  ('syn-pendler-03-t1', 'syn-pendler-03', 'BUS-5A', 'TOG-B', 8, 1),
  ('syn-pendler-04-t1', 'syn-pendler-04', 'S-TOG-F', 'BUS-250S', 5, 1),
  ('syn-pendler-04-t2', 'syn-pendler-04', 'BUS-250S', 'METRO-M2', 7, 2),
  ('syn-pendler-05-t1', 'syn-pendler-05', 'TOG-B', 'BUS-5A', 3, 1),
  ('syn-pendler-06-t1', 'syn-pendler-06', 'METRO-M1', 'BUS-150S', 10, 1);

INSERT INTO active_journey_line (journey_id, line_id) VALUES
  ('syn-pendler-01', 'TOG-A'),
  ('syn-pendler-01', 'BUS-5A'),
  ('syn-pendler-02', 'TOG-A'),
  ('syn-pendler-02', 'METRO-M1'),
  ('syn-pendler-03', 'BUS-5A'),
  ('syn-pendler-03', 'TOG-B'),
  ('syn-pendler-04', 'S-TOG-F'),
  ('syn-pendler-04', 'BUS-250S'),
  ('syn-pendler-04', 'METRO-M2'),
  ('syn-pendler-05', 'TOG-B'),
  ('syn-pendler-05', 'BUS-5A'),
  ('syn-pendler-06', 'METRO-M1'),
  ('syn-pendler-06', 'BUS-150S');
