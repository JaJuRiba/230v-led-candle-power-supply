`timescale 1ns/1ps
module test_lock;
  reg ov=0, inhibit=1, arm=0;
  wire permit;
  lock dut(ov,inhibit,arm,permit);
  integer checks=0;
  task check(input bit wanted);
    begin
      #20;
      if (permit !== wanted) $fatal(1,"permit mismatch at %t",$time);
      checks=checks+1;
    end
  endtask
  initial begin
    check(0);
    arm=1; check(0);
    inhibit=0; check(0); // held arm must not count as a new edge
    arm=0; check(0);
    arm=1; check(1);
    ov=1; #10.7; if (permit !== 0) $fatal(1,"late trip");
    check(0); ov=0; check(0);
    arm=0; check(0);
    ov=1; check(0); arm=1; check(0); ov=0; check(0);
    arm=0; check(0); arm=1; check(1);
    inhibit=1; #10.7; if (permit !== 0) $fatal(1,"late inhibit");
    check(0); ov=1; check(0); inhibit=0; check(0);
    ov=0; check(0);
    arm=0; check(0); arm=1; check(1);
    $display("PASS %0d settled checks and asynchronous clear deadline", checks);
    $finish;
  end
endmodule
