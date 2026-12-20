`timescale 1ns/1ps
module vai_contract_tb;
reg [7:0] addr=0; wire [15:0] dout; ROM d(addr,dout);
initial begin #1;if(dout!==16'hA0A0)$fatal(1,"addr0");addr=1;#1;if(dout!==16'hB1B1)$fatal(1,"addr1");addr=2;#1;if(dout!==16'hC2C2)$fatal(1,"addr2");addr=3;#1;if(dout!==16'hD3D3)$fatal(1,"addr3");$display("VAI_CONTRACT_OK");$finish;end
initial begin #30;$fatal(1,"watchdog");end
endmodule