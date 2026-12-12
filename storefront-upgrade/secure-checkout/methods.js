// https://docs.payu.in/docs/net-banking-codes including supported legacy routes.
const bankChoices = new Map([
["AIRNB","Airtel Payments Bank"],
["ADBB","Andhra Bank (now Union Bank of India)"],
["AUSFNB","AU Small Finance Bank"],
["AUSFCNB","AU Small Finance Bank - Corporate"],
["AXIB","AXIS Bank"],
["AXISCNB","Axis Corporate Netbanking"],
["BANDNB","Bandhan Bank"],
["BBRB","Bank of Baroda"],
["BOICONB","Bank of India - Corporate"],
["BOINB","Bank of India - Retail"],
["BOMB","Bank of Maharashtra"],
["CABB","Canara Bank"],
["SYNDB","Canara Bank (Erstwhile - Syndicate Bank)"],
["CSFBC","Capital Small Finance Bank Corporate"],
["CSFBR","Capital Small Finance Bank Retail"],
["CSBN","Catholic Syrian Bank"],
["CBIB","Central Bank Of India"],
["CUBB","City Union Bank"],
["CRPB","Corporation Bank (now Union Bank of India)"],
["CSMSNB","Cosmos Bank"],
["DCBB","DCB Bank"],
["DSHB","Deutsche Bank"],
["DLNBCORP","Dhanlaxmi Bank - Corporate"],
["DLSB","Dhanlaxmi Bank - Retail"],
["FEDB","Federal Bank"],
["FEDCORP","Federal Bank Corporate"],
["HDFB","HDFC Bank"],
["HDFCCONB","HDFC Bank - Corporate Banking"],
["ICIB","ICICI Bank"],
["ICICICNB","ICICI Corporate Netbanking"],
["IDBB","IDBI Bank"],
["IDBICORP","IDBI Corp Netbanking"],
["IDFCNB","IDFC FIRST Bank"],
["INDSCBNB","INDI CORP"],
["INDB","Indian Bank"],
["ALLB","Indian Bank (Erstwhile Allahabad Bank)"],
["INOB","Indian Overseas Bank"],
["INIB","IndusInd Bank"],
["JAKB","Jammu & Kashmir Bank"],
["JANANB","Jana Small Finance Bank"],
["JSBNB","Janata Sahakari Bank Pune"],
["KRKB","Karnataka Bank"],
["KGBNB","Karnataka Gramin Bank"],
["KRVBC","Karur Vysya - Corporate Banking"],
["KRVB","Karur Vysya Bank"],
["KEGBNB","Kerala Gramin Bank"],
["162B","Kotak Mahindra Bank"],
["KTKBCORP","Kotak Mahindra Bank - Corp Net Banking"],
["OBCB","PNB (Erstwhile - Oriental Bank of Commerce)"],
["UNIB","PNB (Erstwhile - United Bank of India)"],
["PSBNB","Punjab & Sind Bank"],
["PNBB","Punjab National Bank"],
["CPNB","Punjab National Bank - Corporate Banking"],
["RBLNB","RBL Bank"],
["RBLCNB","RBL Corporate Netbanking"],
["SRSWT","Saraswat Bank"],
["SHIVANB","Shivalik Small Finance Bank"],
["SOIB","South Indian Bank"],
["SCBNB","Standard Chartered Bank"],
["SBIB","State Bank of India"],
["SBNCORP","State Bank of India - Corporate"],
["SVCCB","SVC Co-operative Bank - Corporate"],
["SVCNB","SVC Co-operative Bank Limited"],
["TMBB","Tamilnad Mercantile Bank"],
["UCOB","UCO Bank"],
["UCOCNB","UCO Corporate"],
["UJJNB","Ujjivan Bank"],
["UBIBC","Union Bank of India - Corporate Netbanking"],
["UBIB","Union Bank of India - Retail Netbanking"],
["YESB","Yes Bank"]
]);
function matchingBanks(term) {
  const aliases={SBIB:'sbi',SBNCORP:'sbi',PNBB:'pnb',CPNB:'pnb',BBRB:'bob',BOINB:'boi',BOICONB:'boi',INOB:'iob',JAKB:'jk bank',PSBNB:'psb',CSBN:'csb',UBIB:'ubi',UBIBC:'ubi'};
  const clean=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
  return [...bankChoices].filter(([code,name])=>clean(name+' '+(aliases[code]||'')).includes(clean(term)));
}
// Re-enable inline QR only after the merchant S2S route is available.
const inlineQrEnabled = false;
function validBankSelection(code) {
  return code==='hosted' || bankChoices.has(code);
}
function payuDisplayFields(fields, method, bank) {
  const {enforce_paymethod, ...order} = fields;
  if (method === 'upi' && !inlineQrEnabled && enforce_paymethod === 'qr') {
    return {...order, enforce_paymethod:'upi'};
  }
  if (method === 'upi') throw Error('UPI requires a PayU QR session.');
  if (method === 'banking' && enforce_paymethod === 'netbanking' && bank==='hosted') {
    return fields;
  }
  if (method === 'banking' && enforce_paymethod === 'netbanking' && bankChoices.has(bank)) {
    return {...order, pg:'NB', bankcode:bank};
  }
  if (method === 'card' && enforce_paymethod === 'creditcard|debitcard') return fields;
  throw Error('Choose an available payment method.');
}
