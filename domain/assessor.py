from domain.values import Disruption, ImpactEvaluation, ThreatThreshold


class TransferThreatAssessor:
    """Domain service. Vurderer om en forstyrrelse truer et skift.

    Reglen er en antagelse (A7). Den har ingen tilstand og kender ikke databasen.
    """

    def assess(self, transfer, disruption: Disruption, threshold: ThreatThreshold) -> ImpactEvaluation:
        threatened = self._is_threatened(transfer, disruption, threshold)
        return ImpactEvaluation(transfer.transfer_id, disruption.disruption_id, threatened)

    def _is_threatened(self, transfer, disruption, threshold) -> bool:
        # aflysning af en af de to linjer i skiftet truer altid skiftet
        if disruption.kind == "cancellation":
            return disruption.line in (transfer.from_line, transfer.to_line)

        # forsinkelse tæller kun på linjen man kommer fra
        if disruption.line != transfer.from_line:
            return False

        tid_tilbage = transfer.buffer_minutes - disruption.delay_minutes
        return tid_tilbage < threshold.min_buffer_minutes
