module traffic_light(input rst_n,clk,pass_request,output[7:0]clock,output red,yellow,green);
reg[1:0]s;reg[7:0]left;assign clock=left;assign red=s==0;assign green=s==1;assign yellow=s==2;
always@(posedge clk or negedge rst_n)if(!rst_n)begin s<=0;left<=10;end else if(left==1)begin
case(s)0:begin s<=1;left<=60;end 1:begin s<=2;left<=5;end default:begin s<=0;left<=10;end endcase
end else if(s==1 && pass_request && left>10)left<=10;else left<=left-1;endmodule