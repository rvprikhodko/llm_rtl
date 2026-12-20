
`timescale 1ns/1ps
module benchmark_tb;

parameter TEST_WIDTH=8,TEST_DEPTH=16;
reg wclk=0,rclk=0,wrstn=1,rrstn=1,winc=0,rinc=0;
reg[TEST_WIDTH-1:0] wdata=0;wire wfull,rempty;wire[TEST_WIDTH-1:0] rdata;
reg[TEST_WIDTH-1:0] queue[0:8191];integer head=0,tail=0,round,n;reg[TEST_WIDTH-1:0] wanted;
reg auto_mode=0;integer wi,ri;reg[TEST_WIDTH-1:0] read_expected;
asyn_fifo #(.WIDTH(TEST_WIDTH),.DEPTH(TEST_DEPTH)) dut(wclk,rclk,wrstn,rrstn,winc,rinc,wdata,wfull,rempty,rdata);
always begin #5;if(auto_mode)wclk=~wclk;end
always begin #7;if(auto_mode)rclk=~rclk;end
always @(posedge wclk)if(auto_mode)begin
 if(wfull !== 1'b0 && wfull !== 1'b1)$fatal(1,"unknown write flag");
 if(winc && wfull===1'b0)begin
  if(tail-head>=TEST_DEPTH)$fatal(1,"concurrent overflow");queue[tail]=wdata;tail=tail+1;end
end
always @(posedge rclk)if(auto_mode)begin
 if(rempty !== 1'b0 && rempty !== 1'b1)$fatal(1,"unknown read flag");
 if(rinc && rempty===1'b0)begin
  if(tail<=head)$fatal(1,"concurrent underflow");read_expected=queue[head];head=head+1;#1;
  if(rdata !== read_expected)$fatal(1,"concurrent data order got=%h expected=%h",rdata,read_expected);end
end
task w_tick;begin #2;wclk=1;#1;wclk=0;#2;end endtask
task r_tick;begin #3;rclk=1;#1;rclk=0;#2;end endtask
task settle;integer j;begin for(j=0;j<5;j=j+1)begin w_tick;r_tick;end end endtask
task clear_state;
 begin wclk=0;rclk=0;winc=0;rinc=0;wrstn=0;rrstn=0;head=0;tail=0;#1;
  if(wfull !== 1'b0 || rempty !== 1'b1)$fatal(1,"fifo reset flags");wrstn=1;rrstn=1;settle;end
endtask
task push(input reg[7:0] value);
 begin
  if(wfull !== 1'b0)$fatal(1,"unexpected full");
  if(tail-head>=TEST_DEPTH)$fatal(1,"fifo accepted overflow");
  wdata=value;winc=1;queue[tail]=value;tail=tail+1;w_tick;winc=0;
 end
endtask
task pop;
 begin
  if(rempty !== 1'b0)$fatal(1,"unexpected empty");
  if(tail==head)$fatal(1,"fifo accepted underflow");
  wanted=queue[head];head=head+1;rinc=1;r_tick;rinc=0;
  if(rdata !== wanted)$fatal(1,"fifo order got=%h expected=%h head=%0d tail=%0d",rdata,wanted,head,tail);
 end
endtask
initial begin
 clear_state;
 rinc=1;repeat(4)r_tick;rinc=0;settle;
 if(rempty !== 1'b1)$fatal(1,"empty read changed queue");
$display("VAI_RTL_GROUP __TOKEN__ reset_and_empty_reads");
 for(round=0;round<10;round=round+1)begin
  for(n=0;n<TEST_DEPTH;n=n+1)push((round*37+n*13)&255);
  // No settling clock may be needed to assert local full after the 16th accepted write.
  if(wfull !== 1'b1)$fatal(1,"full not asserted at capacity");
  winc=1;wdata=8'hEE;repeat(3)w_tick;winc=0;settle;
  if(wfull !== 1'b1 || rempty !== 1'b0)$fatal(1,"filled flags");
  for(n=0;n<TEST_DEPTH;n=n+1)pop;
  if(rempty !== 1'b1)$fatal(1,"empty not asserted after final read");
  rinc=1;repeat(3)r_tick;rinc=0;settle;
  if(wfull !== 1'b0 || rempty !== 1'b1)$fatal(1,"drained flags");
 end
$display("VAI_RTL_GROUP __TOKEN__ capacity_and_rejected_overflow");$display("VAI_RTL_GROUP __TOKEN__ order_and_pointer_wrap");
 for(round=0;round<20;round=round+1)begin
  for(n=0;n<TEST_DEPTH/2;n=n+1)push((round*19+n)&255);settle;
  for(n=0;n<TEST_DEPTH/4;n=n+1)pop;settle;
  for(n=0;n<TEST_DEPTH/2;n=n+1)begin push((round+n+91)&255);r_tick;end
  settle;repeat(TEST_DEPTH*3/4)pop;settle;
 end
$display("VAI_RTL_GROUP __TOKEN__ different_clock_interleaving");
 repeat(TEST_DEPTH/2)push(8'h55);clear_state;push(8'hA7);settle;pop;settle;
 if(rempty !== 1'b1)$fatal(1,"mid queue reset");
$display("VAI_RTL_GROUP __TOKEN__ mid_queue_reset");
 auto_mode=1;
 fork
  begin for(wi=0;wi<400;wi=wi+1)begin @(negedge wclk);winc=(wi%5!=0);wdata=wi*29+73;end @(negedge wclk);winc=0;end
  begin for(ri=0;ri<800;ri=ri+1)begin @(negedge rclk);rinc=(ri%7!=0);end @(negedge rclk);rinc=0;end
 join
 repeat(5)@(negedge rclk);
 if(head!=tail || tail<20 || rempty !== 1'b1)$fatal(1,"concurrent drain head=%0d tail=%0d empty=%b",head,tail,rempty);
$display("VAI_RTL_GROUP __TOKEN__ concurrent_async_clocks");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
