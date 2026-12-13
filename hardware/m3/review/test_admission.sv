`timescale 1ms/1us
module test_admission;
  reg clk = 0;
  always #0.5 clk = !clk;
  reg common_ok = 1, arm = 1;
  reg [4:0] out_dead = 5'b11111, out_good = 0, fault = 0;
  wire [4:0] run;
  admission dut(clk, common_ok, arm, out_dead, out_good, fault, run);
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
    $display("PASS %0d RUN assertions", checks);
    $finish(0);
  end
endmodule
