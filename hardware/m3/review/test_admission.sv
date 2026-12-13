`timescale 1ms/1us
module test_admission;
  reg clk = 0;
  always #0.5 clk = !clk;
  reg common_ok = 1, arm = 1;
  reg [4:0] out_dead = 5'b11111, out_good = 0, fault = 0;
  reg frame_seq = 0, send_frame = 1;
  reg [4:0] current_valid = '1, current_trip = 0;
  // A complete, timely frame per observation tick unless fault-injected.
  always @(negedge clk) if (send_frame) frame_seq <= !frame_seq;
  wire [4:0] run;
  admission dut(.clk(clk), .common_ok(common_ok), .arm(arm),
                .out_dead(out_dead), .out_good(out_good), .fault(fault),
                .frame_seq(frame_seq), .current_valid(current_valid),
                .current_trip(current_trip), .run(run));
  integer checks = 0;
  localparam integer DWELL = 28;

  task sample(input integer n);
    repeat (n) @(negedge clk);
  endtask

  task expect_run(input [4:0] expected, input string label);
    checks++;
    if (run !== expected)
      $fatal(1, "%s: expected RUN %05b; got %05b at %0t", label, expected, run, $time);
  endtask

  task reset_session;
    common_ok = 0;
    arm = 1;
    out_dead = '1;
    out_good = 0;
    fault = 0;
    current_valid = '1;
    current_trip = 0;
    send_frame = 1;
    sample(1);
    common_ok = 1;
    sample(3);
    expect_run(0, "held ARM after reset");
  endtask

  task fresh_arm;
    arm = 0;
    sample(1);
    arm = 1;
    sample(1);
  endtask

  task healthy(input integer i);
    out_dead[i] = 0;
    out_good[i] = 1;
  endtask

  function [4:0] first_n(input integer n);
    first_n = (1 << n) - 1;
  endfunction

  task advance(input integer i);
    expect_run(first_n(i+1), "one candidate added");
    healthy(i);
    sample(DWELL-1);
    expect_run(first_n(i+1), "no early next command");
    sample(1);
    expect_run(first_n(i+1), "dwell closes without issuing another command");
    sample(1);
    expect_run(first_n(i == 4 ? 5 : i+2), "advance only after qualification");
  endtask

  initial begin
    #0.1;
    reset_session();
    fresh_arm();
    for (integer p = 0; p < 5; p++) advance(p);
    $display("PASS healthy: five staged, 29 ticks between commands");

    for (integer p = 0; p < 5; p++) begin
      reset_session();
      fresh_arm();
      for (integer q = 0; q < 5; q++) advance(q);
      fault[p] = 1;
      sample(1);
      expect_run(5'b11111 ^ (5'b00001 << p), "only failed online port drops");
      fault = 0;
      sample(30);
      expect_run(5'b11111 ^ (5'b00001 << p), "online fault removal does not retry");
    end
    $display("PASS online: rotate latched branch fault across all five outputs");

    for (integer p = 0; p < 5; p++) begin
      reset_session();
      fresh_arm();
      for (integer q = 0; q < p; q++) advance(q);
      sample(DWELL-1);
      expect_run(first_n(p+1), "short still within observation interval");
      sample(1);
      expect_run(first_n(p), "hard short times out without adding commands");
      healthy(p);
      sample(30);
      expect_run(first_n(p), "fault clearance cannot continue startup");
    end
    $display("PASS hard short: rotate staged timeout across all five outputs");

    reset_session();
    fresh_arm();
    advance(0);
    healthy(1);
    sample(22);
    expect_run(3, "voltage match alone cannot admit a port before FLAG blanking");
    fault[1] = 1;
    sample(1);
    expect_run(1, "delayed FLAG rejects a voltage-matched overload");
    fault = 0;
    sample(30);
    expect_run(1, "FLAG recovery does not continue startup");
    $display("PASS delayed FLAG: rejects voltage-matched overload");

    reset_session();
    fresh_arm();
    healthy(0);
    sample(DWELL-1);
    out_good[0] = 0;
    sample(1);
    expect_run(0, "final bad sample rejects transient match");
    reset_session();
    fresh_arm();
    sample(DWELL-1);
    healthy(0);
    sample(1);
    expect_run(0, "single final good sample is insufficient");
    reset_session();
    fresh_arm();
    out_good[0] = 1;   // Contradictory dead and good.
    sample(DWELL);
    expect_run(0, "contradictory sensing is not good");
    $display("PASS match controls: dropout at deadline and late single sample");

    reset_session();
    out_dead[4] = 0;  // Intermediate prebias: not low, not a match.
    fresh_arm();
    expect_run(0, "prebiased inactive output blocks ARM");
    out_dead = '1;
    sample(3);
    expect_run(0, "held ARM does not become valid once prebias clears");
    fresh_arm();
    advance(0);
    healthy(4);      // Unexpected voltage on an uncommanded port.
    sample(1);
    expect_run(1, "inactive voltage aborts admission; prior port preserved");
    sample(30);
    expect_run(1, "no continuing after unexpected inactive voltage");
    $display("PASS inactive checks: prebias before ARM and unexpected voltage during staging");

    reset_session();
    fresh_arm();
    advance(0);
    healthy(1);
    fault[0] = 1;
    sample(1);
    expect_run(0, "fault in already-admitted port aborts pending admission");
    fault = 0;
    sample(30);
    expect_run(0, "aborted trial cannot retry");
    reset_session();
    fresh_arm();
    healthy(0);
    sample(DWELL);
    fault[0] = 1;  // After admission, immediately before the next RUN edge.
    sample(1);
    expect_run(0, "fault outranks next issue");
    $display("PASS previous-stage fault: disables failed port and drops pending candidate");

    reset_session();
    fresh_arm();
    advance(0);
    #0.1 common_ok = 0;
    #0.1 expect_run(0, "common veto removes RUN before next clock");
    #0.1 common_ok = 1;
    #0.1 expect_run(0, "short common veto must not resurrect stale RUN");
    sample(3);
    expect_run(0, "common veto recovery while ARM held");
    out_good = 0;
    out_dead = '1;
    fresh_arm();
    expect_run(1, "fresh ARM after common recovery starts again at port 1");
    $display("PASS common veto: async removal and fresh-edge rearm");

    for (integer p = 0; p < 5; p++) begin
      reset_session();
      fresh_arm();
      for (integer q = 0; q < p; q++) advance(q);
      healthy(p);
      sample(DWELL-1);
      current_trip[p] = 1;   // FLAG silent; voltage still within its window.
      sample(1);
      expect_run(first_n(p), "overcurrent on final trial tick vetoes admission");
      current_trip = 0;
      sample(DWELL+1);
      expect_run(first_n(p), "current fault does not retry or admit next port");

      for (integer invalid = 0; invalid <= 1; invalid++) begin
        reset_session();
        fresh_arm();
        for (integer q = 0; q < 5; q++) advance(q);
        if (invalid) current_valid[p] = 0;
        else current_trip[p] = 1;
        sample(1);
        expect_run(5'b11111 ^ (5'b00001 << p), "only online port with bad current observation drops");
        current_valid = '1;
        current_trip = 0;
        sample(3);
        expect_run(5'b11111 ^ (5'b00001 << p), "valid current recovery cannot restore RUN");
      end
    end
    $display("PASS silent FLAG: current trip during admission; selective trip or invalid while online");

    reset_session();
    current_valid[4] = 0;
    fresh_arm();
    expect_run(0, "invalid inactive receiver blocks ARM");
    current_valid = '1;
    sample(1);
    expect_run(0, "receiver recovery with held ARM cannot start");
    fresh_arm();
    current_valid[0] = 0;
    sample(1);
    expect_run(0, "invalid first trial observation removes RUN without dwell");

    reset_session();
    fresh_arm();
    advance(0);
    healthy(1);
    send_frame = 0;
    sample(2); // One frame may already be staged; next edge repeats it.
    expect_run(0, "frozen frame drops both trial and accepted port");
    send_frame = 1;
    sample(3);
    expect_run(0, "new frames cannot restore commands after a frame loss");

    for (integer parity = 0; parity < 2; parity++) begin
      reset_session();
      fresh_arm();
      for (integer p = 0; p < 5; p++) advance(p);
      #0.001;
      if (frame_seq != parity[0]) begin
        sample(1);
        #0.001;
      end
      if (frame_seq !== parity[0]) $fatal(1, "freeze parity setup failed");
      send_frame = 0;
      sample(1);
      expect_run('1, "last fresh frame is usable");
      sample(1);
      expect_run(0, "missing frame clears every online command on first stale tick");
      send_frame = 1;
      sample(3);
      expect_run(0, "online frame recovery cannot restore commands");
    end
    $display("PASS acquisition: blocks invalid ARM, rejects first invalid trial tick and frozen frames at both levels");
    $display("PASS %0d RUN assertions", checks);
    $finish(0);
  end
endmodule
