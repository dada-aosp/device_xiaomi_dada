package vendor.qti.hardware.radio.qtiradioconfig;

interface IQtiRadioConfig {
    // Transaction 4 matches vendor.qti.hardware.radio.qtiradioconfig V6 HAL.
    // SimType: 1 = physical SIM, 4 = eSIM.
    oneway void setSimType(int serial, in int[] simTypes) = 4;
}
