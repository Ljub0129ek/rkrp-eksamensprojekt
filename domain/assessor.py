from domain.values import Disruption, ImpactEvaluation, ThreatThreshold


class TransferThreatAssessor:
    """Domain service. Vurderer om en forstyrrelse truer et skift.

    Reglen er en antagelse (A7). Den har ingen tilstand og kender ikke databasen.
    Hvis der er en model (porten ThreatPredictor), kan den tilføje en tidlig advarsel.
    Reglen gælder altid først. Fejler modellen, bruger vi kun reglen.
    """

    def __init__(self, predictor=None, min_probability: float = 0.5):
        self.predictor = predictor
        self.min_probability = min_probability

    def assess(self, transfer, disruption: Disruption, threshold: ThreatThreshold) -> ImpactEvaluation:
        regel = self._is_threatened(transfer, disruption, threshold)
        sandsynlighed = self._probability(transfer, disruption)
        tidlig_advarsel = sandsynlighed is not None and sandsynlighed >= self.min_probability
        return ImpactEvaluation(transfer.transfer_id, disruption.disruption_id,
                                regel or tidlig_advarsel, sandsynlighed)

    def _probability(self, transfer, disruption: Disruption) -> float | None:
        # modellen er kun trænet på forsinkelser på linjen man kommer fra
        if self.predictor is None or disruption.kind != "delay":
            return None
        if disruption.line != transfer.from_line:
            return None
        try:
            return self.predictor.miss_probability(transfer, disruption)
        except Exception:  # noqa: BLE001 - en fejl i modellen må aldrig stoppe reglen
            return None  # fallback: kun reglen

    def _is_threatened(self, transfer, disruption, threshold) -> bool:
        # aflysning af en af de to linjer i skiftet truer altid skiftet
        if disruption.kind == "cancellation":
            return disruption.line in (transfer.from_line, transfer.to_line)

        # forsinkelse tæller kun på linjen man kommer fra
        if disruption.line != transfer.from_line:
            return False

        tid_tilbage = transfer.buffer_minutes - disruption.delay_minutes
        return tid_tilbage < threshold.min_buffer_minutes
