`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,valid_in=0;reg[7:0] data_in=0;wire valid_out;wire[9:0] data_out;
integer sums[0:1023],birth[0:1023];integer head=0,tail=0,count=0,sum=0,i,latency=-1,prev_valid=0;
accu dut(clk,rst_n,data_in,valid_in,valid_out,data_out);
initial begin #1;rst_n=0;#1;rst_n=1;
for(i=0;i<1600;i=i+1)begin valid_in=(i<1500 && i%7!=3 && i%13!=1);data_in=(i%19==0)?255:((i*53+(i>>3))&255);
#3;clk=1;if(valid_in)begin sum=sum+data_in;count=count+1;if(count==4)begin sums[tail]=sum;birth[tail]=i;tail=tail+1;sum=0;count=0;end end
#1;if(valid_out!==0 && valid_out!==1)$fatal(1,"ACCU unknown valid");
if(valid_out)begin if(prev_valid)$fatal(1,"ACCU valid pulse >1");if(head>=tail)$fatal(1,"ACCU early/extra output");
if(data_out!==sums[head])$fatal(1,"ACCU sum=%0d expected=%0d",data_out,sums[head]);
if(i-birth[head]<0 || i-birth[head]>1)$fatal(1,"ACCU output phase");
if(latency<0)latency=i-birth[head];else if(i-birth[head]!=latency)$fatal(1,"ACCU inconsistent phase");head=head+1;end
prev_valid=valid_out;if(head<tail && i-birth[head]>1)$fatal(1,"ACCU missing output");#4;clk=0;end
if(head!=tail || head<200)$fatal(1,"ACCU lost groups");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
