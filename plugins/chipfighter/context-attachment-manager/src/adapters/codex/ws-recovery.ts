// One cooldown per thread. Only a verified screenshot rollover allows a
// single upgrade during it. The provider connection and response ID never
// survive the restart. A failed handshake leaves the cooldown in force.
type Block = { until: number; imageTurn?: string; batch?: string };

export type WsAttempt = {
  expectedBatch?: string;
  recovered?: () => void;
  fallback: (imageTurn?: string, batch?: string) => void;
};

export class WsRecovery {
  private blocks = new Map<string, Block>();

  // HTTP reconstructs the grouping of already sent images after a same-size
  // collision, independently of the short WS cooldown.
  imageTurn(thread: string) {
    return this.blocks.get(thread)?.imageTurn;
  }

  open(thread: string, now = Date.now()): WsAttempt | undefined {
    const block = this.blocks.get(thread);
    const pending = block && now <= block.until;
    if (pending && !block.batch) return;
    const expectedBatch = pending ? block.batch : undefined;
    if (block) delete block.batch; // consume before starting the upstream handshake
    return {
      expectedBatch,
      recovered: expectedBatch ? () => {
        if (this.blocks.get(thread) === block) this.blocks.delete(thread);
      } : undefined,
      fallback: (imageTurn, batch) => {
        // A concurrent failure must not be turned into a retry by a late rollover.
        const other = this.blocks.get(thread);
        const failed = Date.now();
        if (batch && other && other !== block && other.until >= failed) return;
        this.blocks.delete(thread);
        this.blocks.set(thread, { until: failed + 60_000, imageTurn, batch });
        if (this.blocks.size > 128) this.blocks.delete(this.blocks.keys().next().value!);
      },
    };
  }
}
