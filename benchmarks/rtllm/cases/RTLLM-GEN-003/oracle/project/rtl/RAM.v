module RAM(input clk,rst_n,write_en,input[7:0]write_addr,input[5:0]write_data,input read_en,input[7:0]read_addr,output reg[5:0]read_data);
reg[5:0] mem[0:7];integer i;always@(posedge clk or negedge rst_n)if(!rst_n)begin read_data<=0;for(i=0;i<8;i=i+1)mem[i]<=0;end else begin
if(write_en && write_addr<8)mem[write_addr]<=write_data;
if(read_en && read_addr<8)read_data<=mem[read_addr];else read_data<=0;end endmodule