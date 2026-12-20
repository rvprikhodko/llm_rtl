module multi_booth_8bit(output reg[15:0]p,output reg rdy,input clk,reset,input[7:0]a,b);
reg[2:0]phase;reg[15:0]pending;
always@(posedge clk or posedge reset)if(reset)begin phase<=0;pending<=0;p<=0;rdy<=0;end else if(!rdy)begin
if(phase==0)pending<=$signed(a)*$signed(b);
if(phase==4)begin p<=pending;rdy<=1;end else phase<=phase+1;end endmodule