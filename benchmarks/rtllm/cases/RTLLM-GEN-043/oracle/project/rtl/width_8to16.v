module width_8to16(input clk,rst_n,valid_in,input[7:0]data_in,output reg valid_out,output reg[15:0]data_out);
reg have_first,pending_valid;reg[7:0]first;reg[15:0]pending_word;
always@(posedge clk or negedge rst_n)if(!rst_n)begin have_first<=0;pending_valid<=0;first<=0;pending_word<=0;valid_out<=0;data_out<=0;end else begin
valid_out<=pending_valid;if(pending_valid)data_out<=pending_word;pending_valid<=0;
if(valid_in)begin if(have_first)begin pending_word<={first,data_in};pending_valid<=1;have_first<=0;end else begin first<=data_in;have_first<=1;end end end endmodule