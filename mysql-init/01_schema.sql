-- Tabeller til Journey Impact Notification (efter ER-diagrammet)
-- Der gemmes ingen position, GPS eller rejsehistorik.

CREATE TABLE journey_watch (
  journey_id    VARCHAR(64) PRIMARY KEY,
  status        VARCHAR(16) NOT NULL DEFAULT 'active',
  registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at  DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE transfer (
  transfer_id    VARCHAR(80) PRIMARY KEY,
  journey_id     VARCHAR(64) NOT NULL,
  from_line_id   VARCHAR(32) NOT NULL,
  to_line_id     VARCHAR(32) NOT NULL,
  buffer_minutes INT NOT NULL,
  sequence_no    INT NOT NULL,
  FOREIGN KEY (journey_id) REFERENCES journey_watch (journey_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- read model: hvilke linjer bruger en aktiv rejse
CREATE TABLE active_journey_line (
  journey_id VARCHAR(64) NOT NULL,
  line_id    VARCHAR(32) NOT NULL,
  PRIMARY KEY (journey_id, line_id),
  INDEX idx_line (line_id),
  FOREIGN KEY (journey_id) REFERENCES journey_watch (journey_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE disruption (
  disruption_id VARCHAR(64) PRIMARY KEY,
  line_id       VARCHAR(32) NOT NULL,
  kind          VARCHAR(16) NOT NULL,
  delay_minutes INT NOT NULL DEFAULT 0,
  assessed_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE impact_evaluation (
  evaluation_id VARCHAR(64) PRIMARY KEY,
  journey_id    VARCHAR(64) NOT NULL,
  transfer_id   VARCHAR(80) NOT NULL,
  disruption_id VARCHAR(64) NOT NULL,
  threatened    BOOLEAN NOT NULL,
  -- sandsynlighed fra modellen. NULL hvis modellen ikke blev brugt
  miss_probability DOUBLE NULL,
  evaluated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  -- samme skift vurderes kun én gang pr. forstyrrelse
  UNIQUE KEY uq_evaluation (transfer_id, disruption_id),
  FOREIGN KEY (journey_id) REFERENCES journey_watch (journey_id),
  FOREIGN KEY (transfer_id) REFERENCES transfer (transfer_id),
  FOREIGN KEY (disruption_id) REFERENCES disruption (disruption_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE impact_notification (
  notification_id VARCHAR(64) PRIMARY KEY,
  journey_id      VARCHAR(64) NOT NULL,
  transfer_id     VARCHAR(80) NOT NULL,
  disruption_id   VARCHAR(64) NOT NULL,
  line_id         VARCHAR(32) NOT NULL,
  cause_kind      VARCHAR(16) NOT NULL,
  cause_text      VARCHAR(255) NOT NULL,
  dispatched_at   DATETIME NOT NULL,
  -- dublet-reglen findes også i databasen
  UNIQUE KEY uq_notification (transfer_id, disruption_id),
  FOREIGN KEY (journey_id) REFERENCES journey_watch (journey_id),
  -- varslet hører til en vurdering
  FOREIGN KEY (transfer_id, disruption_id)
    REFERENCES impact_evaluation (transfer_id, disruption_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE domain_event (
  event_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
  event_type  VARCHAR(64) NOT NULL,
  journey_id  VARCHAR(64) NOT NULL,
  payload     JSON NOT NULL,
  occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (journey_id) REFERENCES journey_watch (journey_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- audit-log: hvem kaldte hvad. Aldrig selve API-nøglen.
CREATE TABLE audit_log (
  audit_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
  logged_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  client_id   VARCHAR(64) NOT NULL,
  method      VARCHAR(8) NOT NULL,
  path        VARCHAR(255) NOT NULL,
  status_code INT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
