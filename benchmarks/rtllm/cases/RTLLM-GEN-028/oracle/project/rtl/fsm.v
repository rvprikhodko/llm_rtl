module fsm(input IN,output MATCH,input CLK,RST);reg[3:0]h;reg[2:0]count;
always@(posedge CLK or posedge RST)if(RST)begin h<=0;count<=0;end else begin h<={h[2:0],IN};if(count<4)count<=count+1;end
assign MATCH=!RST && count>=4 && h==4'b1001 && IN;endmodule